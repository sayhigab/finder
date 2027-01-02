"""Private checkpoint for one acquired NOAA batch; never add its ZIP to Git.
This module creates an archival copy of already verified local media only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import os
import zipfile

import noaa_presence_acquire as acq
import noaa_presence_metadata as meta
import noaa_presence_select as select

SOURCE_NOTICE=("NOAA Puget Sound Nearshore Fish, LILA snapshot 2023-08-19.\n"
               "Source: https://lila.science/datasets/noaa-puget-sound-nearshore-fish\n"
               "Citation: https://doi.org/10.1038/s41597-023-02557-6\n"
               "Data license: CDLA-Permissive-1.0, https://cdla.dev/permissive-1-0/\n"
               "Private development checkpoint; not a scientific benchmark or publication.\n"
               "Do not identify anonymized locations or redistribute without preserving applicable terms.\n")

def pack(root,plan,batch,start,stop,dest):
    if not 0<=start<stop<=341 or stop-start>64:raise ValueError("Invalid batch")
    payload,_=select.select(root,plan)
    if hashlib.sha256(payload).hexdigest()!=acq.EXPECTED_SELECTION:
        raise ValueError("Frozen selection mismatch")
    rows=json.loads(payload)["rows"]
    return pack_rows(root,rows,acq.EXPECTED_SELECTION,batch,start,stop,dest)

def pack_rows(root,rows,selection_pin,batch,start,stop,dest):
    if not 0<=start<stop<=len(rows) or stop-start>64:raise ValueError("Invalid batch")
    index,_=meta.archive_index(root)
    manifest,count=acq.verify_prefix(batch,rows,index,start,stop)
    if manifest is None or count!=stop-start:raise ValueError("Incomplete batch")
    m=manifest.read_bytes()
    receipt={"schema":"finder-noaa-private-batch-checkpoint-v1","start":start,"stop":stop,
             "selection_sha256":selection_pin,"manifest_sha256":hashlib.sha256(m).hexdigest(),
             "image_count":count}
    def add(z,name,raw):
        info=zipfile.ZipInfo(name,(2027,1,2,0,0,0));info.compress_type=zipfile.ZIP_STORED
        info.external_attr=0o100600<<16
        z.writestr(info,raw)
    parent=dest.parent.resolve()
    if any((d/".git").exists() for d in (parent,*parent.parents)):
        raise ValueError("Private archive cannot be stored in Git")
    fd=os.open(dest,os.O_RDWR|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w+b") as file:
        with zipfile.ZipFile(file,"w") as z:
            add(z,"SOURCE.txt",SOURCE_NOTICE.encode())
            add(z,"checkpoint.json",json.dumps(receipt,sort_keys=True,separators=(",",":")).encode())
            add(z,"acquisition.jsonl",m)
            for i in range(start,stop):add(z,f"{i:04d}.img",(batch/f"{i:04d}.img").read_bytes())
    with zipfile.ZipFile(dest) as z:
        expected={"SOURCE.txt","checkpoint.json","acquisition.jsonl",*(f"{i:04d}.img" for i in range(start,stop))}
        if set(z.namelist())!=expected or len(z.infolist())!=len(expected) or z.testzip() is not None:
            raise ValueError("ZIP checkpoint failed")
        if z.read("acquisition.jsonl")!=m:raise ValueError("Manifest changed")
        for line in m.splitlines():
            entry=json.loads(line)
            if hashlib.sha256(z.read(f"{entry['ordinal']:04d}.img")).hexdigest()!=entry["sha256"]:
                raise ValueError("ZIP image changed")
    return {**receipt,"archive_bytes":dest.stat().st_size,
            "archive_sha256":hashlib.sha256(dest.read_bytes()).hexdigest()}

def restore(root,plan,archive,archive_pin,batch,start,stop):
    if not 0<=start<stop<=341 or stop-start>64:raise ValueError("Invalid batch")
    if archive.is_symlink() or not archive.is_file() or not 0<archive.stat().st_size<=64*1024*1024:
        raise ValueError("Unsafe archive")
    raw=archive.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=archive_pin:raise ValueError("Archive pin mismatch")
    payload,_=select.select(root,plan)
    if hashlib.sha256(payload).hexdigest()!=acq.EXPECTED_SELECTION:
        raise ValueError("Frozen selection mismatch")
    rows=json.loads(payload)["rows"]
    return restore_rows(root,rows,acq.EXPECTED_SELECTION,archive,archive_pin,batch,start,stop)

def restore_rows(root,rows,selection_pin,archive,archive_pin,batch,start,stop):
    if not 0<=start<stop<=len(rows) or stop-start>64:raise ValueError("Invalid batch")
    if archive.is_symlink() or not archive.is_file() or not 0<archive.stat().st_size<=64*1024*1024:
        raise ValueError("Unsafe archive")
    raw=archive.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=archive_pin:raise ValueError("Archive pin mismatch")
    index,_=meta.archive_index(root)
    target=batch.resolve()
    if any((d/".git").exists() for d in (target,*target.parents)) or batch.exists():
        raise ValueError("Separate new private destination required")
    import io, posixpath, binascii, stat
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        expected={"SOURCE.txt","checkpoint.json","acquisition.jsonl",*(f"{i:04d}.img" for i in range(start,stop))}
        if set(z.namelist())!=expected or len(z.infolist())!=len(expected):
            raise ValueError("Unexpected archive membership")
        for info in z.infolist():
            if info.is_dir() or info.flag_bits&1 or info.compress_type!=zipfile.ZIP_STORED or stat.S_IFMT(info.external_attr>>16) not in (0,stat.S_IFREG) or not 0<info.file_size<=1024*1024:
                raise ValueError("Unsafe checkpoint member")
        if z.read("SOURCE.txt")!=SOURCE_NOTICE.encode():
            raise ValueError("Source notice mismatch")
        m=z.read("acquisition.jsonl")
        receipt=json.loads(z.read("checkpoint.json"))
        expected_receipt={"schema":"finder-noaa-private-batch-checkpoint-v1","start":start,"stop":stop,
                          "selection_sha256":selection_pin,"manifest_sha256":hashlib.sha256(m).hexdigest(),
                          "image_count":stop-start}
        if receipt!=expected_receipt:raise ValueError("Checkpoint receipt mismatch")
        entries=[json.loads(line) for line in m.splitlines()]
        if [e["ordinal"] for e in entries]!=list(range(start,stop)):
            raise ValueError("Invalid manifest order")
        verified={}
        for entry in entries:
            i=entry["ordinal"];row=rows[i];source=index[posixpath.basename(row["file"])]
            name=f"{i:04d}.img";data=z.read(name)
            if (set(entry)!={"ordinal","sha256","bytes","crc32"} or type(entry["ordinal"]) is not int
                or type(entry["bytes"]) is not int or type(entry["crc32"]) is not int
                or len(data)!=entry["bytes"] or len(data)!=source.file_size or binascii.crc32(data)&0xffffffff!=source.CRC
                or entry["crc32"]!=source.CRC
                or acq.check_image(data,row["width"],row["height"])!=entry["sha256"]):
                raise ValueError("Checkpoint image identity mismatch")
            verified[name]=data
    batch.mkdir(mode=0o700)
    for name,data in {"acquisition.jsonl":m,**verified}.items():
        fd=os.open(batch/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as dst:dst.write(data)
    _,count=acq.verify_prefix(batch,rows,index,start,stop)
    return {**expected_receipt,"restored":count,"archive_sha256":archive_pin}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for command in ("pack","restore"):
        sp=sub.add_parser(command)
        for name in ("root","plan","batch","archive"):sp.add_argument(name,type=Path)
        sp.add_argument("--start",type=int,required=True);sp.add_argument("--stop",type=int,required=True)
        if command=="restore":sp.add_argument("--archive-sha256",required=True)
    a=p.parse_args()
    result=pack(a.root,a.plan,a.batch,a.start,a.stop,a.archive) if a.command=="pack" else restore(a.root,a.plan,a.archive,a.archive_sha256,a.batch,a.start,a.stop)
    print(json.dumps(result,sort_keys=True))
