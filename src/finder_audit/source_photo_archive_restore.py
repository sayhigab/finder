"""Offline bounded private restoration of pinned development source-photo archives."""
import argparse
from collections import defaultdict
import io
import json
import os
from pathlib import Path
import secrets
import stat
import sys
import zipfile
import zlib

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import source_photo_rights_hold as rights

SCHEMA = "finder-source-photo-archive-restore-v1"
MAX_MANIFEST = 8 * 1024 * 1024
MAX_ARCHIVES = 128
MAX_ARCHIVE = 256 * 1024 * 1024
MAX_COMPRESSED = 1024 * 1024 * 1024
MAX_EXPANDED = 2 * 1024 * 1024 * 1024
MAX_SELECTED = 512 * 1024 * 1024
MAX_MEMBERS = 50_000


def positive_size(value, limit):
    return type(value) is int and 0 < value <= limit


def member_name(value, directory=False):
    if (not isinstance(value,str) or not value or len(value)>1024 or not value.isprintable()
            or "\\" in value or ":" in value or value.startswith("/")):
        r.fail("Unsafe ZIP member name")
    path = value[:-1] if directory and value.endswith("/") else value
    if any(segment in ("", ".", "..") for segment in path.split("/")):
        r.fail("Unsafe ZIP member path")
    return path


def manifest(raw, manifest_file):
    obj = h._json(raw, "archive restore manifest")
    r.keys(obj, ("schema", "usage", "registry", "boxes", "holds", "archives", "originals"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE or not isinstance(obj["archives"],list)
            or not 1 <= len(obj["archives"]) <= MAX_ARCHIVES or not isinstance(obj["originals"],list)
            or not 1 <= len(obj["originals"]) <= r.MAX_ROWS):
        r.fail("Invalid archive restore manifest bounds")
    input_names = {manifest_file}
    outputs = set()
    for kind in ("registry","boxes","holds"):
        entry = obj[kind]
        r.keys(entry,("file","sha256"))
        name = v._name(entry["file"])
        if name in input_names or not h._sha(entry["sha256"]):
            r.fail("Distinct pinned metadata files required")
        input_names.add(name);outputs.add(name)
    archives = {}
    for entry in obj["archives"]:
        r.keys(entry,("file","sha256","bytes"))
        name = v._name(entry["file"])
        if name in input_names or not h._sha(entry["sha256"]) or not positive_size(entry["bytes"],MAX_ARCHIVE):
            r.fail("Invalid or repeated archive declaration")
        input_names.add(name);archives[name] = entry
    originals = {};used_members=set()
    for entry in obj["originals"]:
        r.keys(entry,("file","archive","entry","sha256","bytes"))
        name = v._name(entry["file"])
        archive = v._name(entry["archive"])
        member = member_name(entry["entry"])
        key = (archive,member)
        if (name in outputs or name in input_names or archive not in archives or key in used_members
                or not h._sha(entry["sha256"]) or not positive_size(entry["bytes"],h.MAX_IMAGE_BYTES)):
            r.fail("Invalid or repeated original restoration mapping")
        outputs.add(name);used_members.add(key);originals[name]=entry
    if (set(archives) != {entry["archive"] for entry in originals.values()}
            or sum(a["bytes"] for a in archives.values()) > MAX_COMPRESSED
            or sum(a["bytes"] for a in originals.values()) > MAX_SELECTED):
        r.fail("Unused archive or aggregate restore bounds exceeded")
    return obj,archives,originals


def validate_registry(fd, obj, originals):
    registry = r.read_input(fd,obj["registry"]["file"],obj["registry"]["sha256"],r.REGISTRY)
    expected = {}
    for row in registry["rows"]:
        identity = (row["sha256"],row["bytes"])
        name = row["file"]
        if name in expected and expected[name] != identity:
            r.fail("Conflicting registry original identity")
        expected[name] = identity
    actual = {name:(entry["sha256"],entry["bytes"]) for name,entry in originals.items()}
    if expected != actual:
        r.fail("Archive mappings must cover exactly all registry originals")
    return registry


def inspect_members(archive):
    infos = archive.infolist()
    if len(infos)>MAX_MEMBERS:
        r.fail("ZIP member count exceeds bound")
    indexed = {};kinds={}
    for info in infos:
        is_dir = info.is_dir()
        name = member_name(info.filename,is_dir)
        # Original filename may contain NUL truncated by zipfile; reject.
        mode = (info.external_attr >> 16) & 0xffff
        kind = stat.S_IFMT(mode)
        if (info.orig_filename != info.filename or name in kinds or info.flag_bits & 1
                or kind not in (0, stat.S_IFDIR if is_dir else stat.S_IFREG)
                or info.external_attr & 0x8 or info.compress_type not in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED)
                or info.file_size < 0 or info.compress_size < 0 or info.file_size > MAX_ARCHIVE
                or (is_dir and info.file_size != 0)):
            r.fail("Unsafe, duplicate or unsupported ZIP member")
        kinds[name] = is_dir
        if not is_dir:
            indexed[name]=info
    # A regular member may not also be an ancestor of another member.
    for name in kinds:
        parts = name.split("/")
        if any(kinds.get("/".join(parts[:i])) is False for i in range(1,len(parts))):
            r.fail("ZIP member path type conflict")
    return indexed,len(infos),sum(i.file_size for i in infos)


def read_metadata(input_fd, stage_fd, obj, written):
    for kind,bound in (("registry",r.MAX_JSON),("boxes",d.MAX_MANIFEST),("holds",rights.MAX_JSON)):
        entry=obj[kind];name=entry["file"]
        raw=v._private_read(input_fd,name,bound,kind)
        v._pin(raw,entry["sha256"],kind)
        r.output_file(stage_fd,name,raw)
        written.add(name)


def restore_archives(input_fd, stage_fd, archives, originals, written):
    grouped=defaultdict(list)
    for entry in originals.values():grouped[entry["archive"]].append(entry)
    members=expanded=0
    for name,entry in archives.items():
        data=v._private_read(input_fd,name,MAX_ARCHIVE,"source ZIP archive")
        if len(data)!=entry["bytes"]:r.fail("Archive byte count mismatch")
        v._pin(data,entry["sha256"],"source ZIP archive")
        with zipfile.ZipFile(io.BytesIO(data),"r") as archive:
            index,count,size=inspect_members(archive)
            members+=count;expanded+=size
            if members>MAX_MEMBERS or expanded>MAX_EXPANDED:r.fail("Aggregate ZIP bounds exceeded")
            for original in grouped[name]:
                info=index.get(original["entry"])
                if info is None or info.file_size!=original["bytes"]:
                    r.fail("Missing or mismatched exact ZIP member")
                # Never extract using member paths. Read bounded bytes, verify
                # CRC via zipfile and SHA/length, then write declared basename.
                with archive.open(info) as stream:
                    raw=stream.read(h.MAX_IMAGE_BYTES+1)
                if len(raw)!=original["bytes"]:r.fail("Restored original byte count mismatch")
                v._pin(raw,original["sha256"],"restored original")
                r.output_file(stage_fd,original["file"],raw)
                written.add(original["file"])
    return members


def audit(stage_fd,obj,registry):
    reg,boxes,holds=(obj[kind] for kind in ("registry","boxes","holds"))
    validated,gallery,regions,_=s.reviewed_gallery(stage_fd,reg["file"],reg["sha256"],boxes["file"],boxes["sha256"],
                                                    [reg["file"],boxes["file"],holds["file"]],
                                                    holds["file"],holds["sha256"])
    if h._canonical(validated)!=h._canonical(registry):r.fail("Restored registry changed during audit")
    raw=v._private_read(stage_fd,holds["file"],rights.MAX_JSON,"restored rights hold")
    v._pin(raw,holds["sha256"],"restored rights hold")
    held=rights.read_holds(raw,reg["sha256"],registry["rows"])
    if set(held)&set(regions):r.fail("Filtered gallery contains an explicitly held record")
    rights.require_all_linked_gallery_held(registry["rows"],held,set(regions))
    return len(gallery),len(held)


def run(input_root, output_root, manifest_file, manifest_pin, usage):
    if usage!=r.USAGE:r.fail("Explicit development usage required")
    with v._root_fd(input_root) as input_fd, v._root_fd(output_root) as output_fd:
        src,dst=os.fstat(input_fd),os.fstat(output_fd)
        if (src.st_dev,src.st_ino)==(dst.st_dev,dst.st_ino) or os.listdir(output_fd):
            r.fail("Separate empty private output root required")
        raw=v._private_read(input_fd,manifest_file,MAX_MANIFEST,"archive restore manifest")
        v._pin(raw,manifest_pin,"archive restore manifest")
        obj,archives,originals=manifest(raw,manifest_file)
        stage=".finder-restore-"+secrets.token_hex(16)
        stage_fd=None;created=False;promoted=[];success=False
        try:
            os.mkdir(stage,0o700,dir_fd=output_fd);created=True
            stage_fd=os.open(stage,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=output_fd)
            written=set()
            read_metadata(input_fd,stage_fd,obj,written)
            registry=validate_registry(stage_fd,obj,originals)
            member_count=restore_archives(input_fd,stage_fd,archives,originals,written)
            gallery_count,held_count=audit(stage_fd,obj,registry)
            expected={entry["file"]:entry["sha256"] for entry in originals.values()}
            expected.update({obj[kind]["file"]:obj[kind]["sha256"] for kind in ("registry","boxes","holds")})
            if written!=set(expected) or set(os.listdir(stage_fd))!=written or set(os.listdir(output_fd))!={stage}:
                r.fail("Restore staging membership mismatch")
            for name in sorted(written):
                # Hardlink is exclusive and same-fs, never overwrites. Remove
                # staged link immediately so final readback requires nlink=1.
                info=os.stat(name,dir_fd=stage_fd,follow_symlinks=False)
                os.link(name,name,src_dir_fd=stage_fd,dst_dir_fd=output_fd,follow_symlinks=False)
                promoted.append((name,info.st_dev,info.st_ino))
                os.unlink(name,dir_fd=stage_fd)
                data=v._private_read(output_fd,name,max(r.MAX_JSON,h.MAX_IMAGE_BYTES),"restored file")
                v._pin(data,expected[name],"restored file")
            if set(os.listdir(output_fd))!=set(expected)|{stage}:r.fail("Unexpected output files")
            os.fsync(output_fd);success=True
        finally:
            if not success:
                for name,dev,ino in reversed(promoted):
                    try:
                        current=os.stat(name,dir_fd=output_fd,follow_symlinks=False)
                        if (current.st_dev,current.st_ino)==(dev,ino):os.unlink(name,dir_fd=output_fd)
                    except FileNotFoundError:pass
            if stage_fd is not None:
                try:
                    for name in os.listdir(stage_fd):os.unlink(name,dir_fd=stage_fd)
                finally:os.close(stage_fd)
            if created:os.rmdir(stage,dir_fd=output_fd)
            os.fsync(output_fd)
    return {"schema":SCHEMA,"usage":r.USAGE,"status":"development_archive_restored","manifest_sha256":manifest_pin,
            "registry_sha256":obj["registry"]["sha256"],"boxes_sha256":obj["boxes"]["sha256"],"holds_sha256":obj["holds"]["sha256"],
            "registry_records":len(registry["rows"]),"original_files_restored":len(originals),"metadata_files_restored":3,
            "archives_verified":len(archives),"archive_members_checked":member_count,"reviewed_gallery_assets":gallery_count,
            "held_registry_records":held_count,"rights_certified":False,"model_eligible":False,"training_performed":False,
            "scientific_validation":False,"independence_certified":False}


class Parser(argparse.ArgumentParser):
    def error(self,message):super().error("Invalid archive restore arguments")


def main(argv=None):
    parser=Parser(description=__doc__)
    for name in ("input-root","output-root"):parser.add_argument("--"+name,type=Path,required=True)
    for name in ("manifest","manifest-sha256"):parser.add_argument("--"+name,required=True)
    parser.add_argument("--usage",choices=[r.USAGE],required=True)
    a=parser.parse_args(argv)
    try:result=run(a.input_root,a.output_root,a.manifest,a.manifest_sha256,a.usage)
    except (h.NasoFieldError,ValueError,TypeError,OSError,ArithmeticError,RuntimeError,KeyError,Warning,zipfile.BadZipFile,
            zlib.error,NotImplementedError,EOFError):
        print("Archive restore blocked: invalid private archives, mappings, pins, audit, or output.",file=sys.stderr);return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False));return 0


if __name__=="__main__":sys.exit(main())
