"""Bounded private media acquisition for the frozen NOAA presence plan.
No raw media, labels or source IDs are printed. Explicit network use.
"""
import argparse
import binascii
import hashlib
import io
import json
import os
from pathlib import Path
import posixpath
import struct
import urllib.parse
import urllib.request

from PIL import Image
import noaa_presence_metadata as meta
import noaa_presence_select as selection

URL="https://storage.googleapis.com/public-datasets-lila/noaa-psnf/noaa_estuary_fish-images.zip"
LIMIT=1_048_576
EXPECTED_SELECTION="5a9c24c1afd7176e852f09a67c2ae1dddb6f8ec88d1e3450995e18d236d326f6"

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        raise ValueError("Unexpected redirect")

def ranged(start,size):
    if not 0<=start<meta.SIZE or not 0<size<=LIMIT or start+size>meta.SIZE:
        raise ValueError("Range out of bounds")
    end=start+size-1
    url=URL+"?"+urllib.parse.urlencode({"generation":meta.GENERATION,
                                        "ifGenerationMatch":meta.GENERATION})
    request=urllib.request.Request(url,headers={"Range":f"bytes={start}-{end}",
                                               "Accept-Encoding":"identity"})
    opener=urllib.request.build_opener(NoRedirect())
    with opener.open(request,timeout=30) as response:
        if (response.status!=206 or response.headers.get("Content-Range")!=f"bytes {start}-{end}/{meta.SIZE}"
            or response.headers.get("x-goog-generation")!=meta.GENERATION
            or response.headers.get("Content-Encoding","identity")!="identity"):
            raise ValueError("Unexpected response range or generation")
        raw=response.read(size+1)
    if len(raw)!=size:raise ValueError("Incorrect range length")
    return raw

def member(row,fetch=ranged):
    header=fetch(row.header_offset,30)
    signature,version,flags,method,tm,dt,crc,csize,fsize,nlen,xlen=struct.unpack("<4s5H3I2H",header)
    if (signature!=b"PK\x03\x04" or flags!=row.flag_bits or method!=0 or flags&1
        or not 0<nlen<=4096 or not 0<=xlen<=65535):
        raise ValueError("Invalid local header")
    if not flags&8 and (crc,csize,fsize)!=(row.CRC,row.compress_size,row.file_size):
        raise ValueError("Local size or CRC mismatch")
    size=nlen+xlen+row.compress_size
    if row.header_offset+30+size>meta.OFFSET or size>LIMIT:
        raise ValueError("Member overlaps index or exceeds limit")
    blob=fetch(row.header_offset+30,size)
    name=blob[:nlen].decode("utf-8" if flags&0x800 else "cp437",errors="strict")
    if name!=row.filename:raise ValueError("Local filename mismatch")
    raw=blob[nlen+xlen:]
    if len(raw)!=row.file_size or binascii.crc32(raw)&0xffffffff!=row.CRC:
        raise ValueError("Member CRC mismatch")
    return raw

def check_image(raw,w,h):
    if not all(type(x) is int and 0<x<=4096 for x in (w,h)):
        raise ValueError("Unexpected annotated dimensions")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format not in ("JPEG","PNG") or im.size!=(w,h):
            raise ValueError("Unexpected format or dimensions")
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:im.load()
    return hashlib.sha256(raw).hexdigest()

def verify_prefix(out,rows,index,start,stop):
    manifest=out/"acquisition.jsonl"
    if not manifest.exists():return None,0
    if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_mode&0o077:
        raise ValueError("Unsafe manifest")
    completed=0
    for j,line in enumerate(manifest.read_text().splitlines()):
        i=start+j;stored=json.loads(line)
        if (i>=stop or set(stored)!={"ordinal","sha256","bytes","crc32"}
            or type(stored["ordinal"]) is not int or stored["ordinal"]!=i
            or type(stored["bytes"]) is not int or type(stored["crc32"]) is not int):
            raise ValueError("Wrong acquisition receipt contract")
        dest=out/f"{i:04d}.img"
        if (dest.is_symlink() or not dest.is_file() or dest.stat().st_mode&0o077
            or dest.stat().st_size!=stored["bytes"]):
            raise ValueError("Stored image missing or unsafe")
        row=rows[i];archive=index[posixpath.basename(row["file"])]
        raw=dest.read_bytes()
        if (len(raw)!=archive.file_size or binascii.crc32(raw)&0xffffffff!=archive.CRC or stored["crc32"]!=archive.CRC
            or check_image(raw,row["width"],row["height"])!=stored["sha256"]):
            raise ValueError("Stored image differs from pinned provenance")
        completed+=1
    if set(p.name for p in out.iterdir())!={"acquisition.jsonl",*(f"{i:04d}.img" for i in range(start,start+completed))}:
        raise ValueError("Unexpected output contents")
    return manifest,completed

def run(root,plan,out,start,stop,resume=False):
    if type(start) is not int or type(stop) is not int or not 0<=start<stop<=341 or stop-start>64:
        raise ValueError("Use a bounded contiguous segment of at most 64")
    payload,_=selection.select(root,plan)
    if hashlib.sha256(payload).hexdigest()!=EXPECTED_SELECTION:
        raise ValueError("Frozen private selection mismatch")
    rows=json.loads(payload)["rows"]
    index,_=meta.archive_index(root)
    target=out.resolve()
    if any((d/".git").exists() for d in (target,*target.parents)):
        raise ValueError("Private acquisition cannot be stored in Git")
    if out.is_symlink() or (out.exists() and (not out.is_dir() or out.stat().st_mode&0o077)):
        raise ValueError("Unsafe private output")
    out.mkdir(mode=0o700,exist_ok=True)
    manifest,completed=verify_prefix(out,rows,index,start,stop)
    if manifest is None:
        if resume or any(out.iterdir()):raise ValueError("Unexpected new output contents")
        manifest=out/"acquisition.jsonl"
        fd=os.open(manifest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    else:
        if not resume:raise ValueError("Explicit resume required")
        fd=os.open(manifest,os.O_WRONLY|os.O_APPEND)
    with os.fdopen(fd,"a") as log:
        for i in range(start+completed,stop):
            row=rows[i];archive=index[posixpath.basename(row["file"])]
            raw=member(archive)
            digest=check_image(raw,row["width"],row["height"])
            dest=out/f"{i:04d}.img"
            f=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(f,"wb") as dst:dst.write(raw)
            log.write(json.dumps({"ordinal":i,"sha256":digest,"bytes":len(raw),"crc32":archive.CRC},sort_keys=True)+"\n")
            log.flush();os.fsync(log.fileno())
            print(f"Verified {i-start+1}/{stop-start} selected members",flush=True)
    _,completed=verify_prefix(out,rows,index,start,stop)
    if completed!=stop-start:raise ValueError("Incomplete segment")
    return {"segment_start":start,"segment_stop":stop,"acquired":completed,"selected":len(rows),
            "manifest_sha256":hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "private_selection_sha256":EXPECTED_SELECTION,"full_archive_downloaded":False,
            "near_duplicate_audit_complete":False,"training_performed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path);p.add_argument("plan",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--start",type=int,required=True);p.add_argument("--stop",type=int,required=True)
    p.add_argument("--resume",action="store_true")
    args=p.parse_args()
    print(json.dumps(run(args.root,args.plan,args.output,args.start,args.stop,args.resume),sort_keys=True))
