"""Fixed 16-channel TIFF feasibility check against the public CPJUMP1 listing."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct
import urllib.parse
import urllib.request

from cpjump1_sites import objects, PLATE, ACQUISITION, PREFIX, digest

INVENTORY_SHA = "687d1e6f0a5a88801e19d6c07061019be9067fb5a38fe7cef4daadcbbffacef2"
PLAN_SHA = "5efbd6f4b5ff1501cecb5d47d13bbda1b8aeb09ed1d7c4cd188039cc31e64a8f"
CHANNELS_SHA = "d4f3a9f86da9eb40f1409bda3e96d0cca17cbf49e3faa2ad4c48b878050debfd"
FIELDS=("acquisition_id","plate_id","well_id","site_id","channel_id","split","image")


def select(listing, canonical):
    for name, expected in (("inventory.csv",INVENTORY_SHA),("wells.csv",PLAN_SHA),("channels.csv",CHANNELS_SHA)):
        if digest(canonical/name)!=expected:
            raise ValueError("Pinned canonical inventory differs; do not silently replace cohort")
    with (canonical/"inventory.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    keys=sorted({(r["well_id"],r["site_id"]) for r in rows})
    chosen=[r for r in rows if (r["well_id"],r["site_id"]) in (keys[0],keys[-1])]
    listing_rows,_=objects(listing)
    sizes=dict(listing_rows)
    lock=[]
    if len(chosen)!=16: raise ValueError("Fixed selection must have sixteen files")
    for i,r in enumerate(chosen,1):
        if r["plate_id"]!=PLATE or r["acquisition_id"]!=ACQUISITION or not r["file_reference"].startswith(PREFIX):
            raise ValueError("Unexpected source prefix")
        size=sizes[r["file_reference"]]
        if not 0<size<=8*1024**2: raise ValueError("Individual download cap")
        lock.append(dict(r,size=size,image=f"sample-{i:02d}.tiff"))
    if sum(r["size"] for r in lock)>64*1024**2: raise ValueError("Sample download cap")
    return lock


def fetch(lock, output):
    output.mkdir(parents=True,exist_ok=False)
    local=output/"local"
    local.mkdir()
    (output/"selection.json").write_text(json.dumps(lock,indent=2),encoding="utf-8")
    for row in lock:
        url="https://cellpainting-gallery.s3.amazonaws.com/"+urllib.parse.quote(row["file_reference"],safe="/")
        with urllib.request.urlopen(url,timeout=30) as handle:
            raw=handle.read(row["size"]+1)
        if len(raw)!=row["size"]: raise ValueError("Listed size differs; stop")
        (local/row["image"]).write_bytes(raw)
        row["sha256"]=hashlib.sha256(raw).hexdigest()
    (output/"download.json").write_text(json.dumps(lock,indent=2),encoding="utf-8")
    with (output/"manifest.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f);writer.writerow(FIELDS)
        for row in lock:
            writer.writerow([row[k] for k in FIELDS[:5]]+["validation",row["image"]])
    print(f"Saved {len(lock)} fixed TIFFs locally; {sum(r['size'] for r in lock)} bytes")


def verify(lock, sample, canonical, report):
    # Independent TIFF decoder, not Pillow or Finder's inspector.
    import tifffile
    import imagecodecs
    with (sample/"manifest.csv").open(newline="",encoding="utf-8") as f:
        manifest=list(csv.DictReader(f))
    expected=[{**{k:r[k] for k in FIELDS[:5]},"split":"validation","image":r["image"]} for r in lock]
    assert manifest==expected
    digests=[]
    pixels=0
    for row in lock:
        path=sample/"local"/row["image"]
        raw=path.read_bytes()
        assert len(raw)==row["size"]
        with tifffile.TiffFile(path) as t:
            assert len(t.pages)==1
            page=t.pages[0]
            array=page.asarray()
            assert array.shape==(1080,1080) and array.dtype.kind=="u" and array.dtype.itemsize==2
            assert page.compression.name=="LZW"
        h=hashlib.sha256(struct.pack(">QQB",array.shape[1],array.shape[0],16))
        h.update(array.astype("<u2",copy=False).tobytes(order="C"))
        digests.append([hashlib.sha256(raw).hexdigest(),h.hexdigest()])
        pixels+=array.size
    combined=hashlib.sha256(json.dumps(digests,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    result=json.loads(report.read_text(encoding="utf-8"))
    assert result["source_sha256"]=={"metadata":digest(sample/"manifest.csv"),"channels":digest(canonical/"channels.csv"),
                                     "ordered_file_and_pixel_digests":combined}
    assert result["shape_histogram"]==[{"width":1080,"height":1080,"bit_depth":16,"decoded_tiffs":16}]
    counts=result["counts"]
    for key,value in {"decoded_tiffs":16,"sixteen_bit_tiffs":16,"eight_bit_tiffs":0,
                      "well_records":2,"observed_sites":2,"complete_geometry_sites":2,
                      "decoded_pixels":pixels,"total_file_bytes":sum(r["size"] for r in lock),
                      "missing_expected_channel_slots":0,"unexpected_channel_rows":0,
                      "sites_with_shape_mismatch":0,"sites_with_mixed_bit_depth":0,
                      "repeated_byte_groups":0,"repeated_pixel_groups":0}.items():
        assert counts[key]==value,key
    print(json.dumps({"reference_agrees":True,"decoder":tifffile.__version__,
                      "imagecodecs":imagecodecs.__version__,"files":16,"pixels":pixels,
                      "ordered_file_and_pixel_digests":combined},indent=2))


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    for command in ("fetch","verify"):
        s=sub.add_parser(command)
        s.add_argument("--listing",required=True,type=Path)
        s.add_argument("--canonical",required=True,type=Path)
        s.add_argument("--sample",required=True,type=Path)
        if command=="verify": s.add_argument("--report",required=True,type=Path)
    args=p.parse_args()
    lock=select(args.listing,args.canonical)
    if args.command=="fetch": fetch(lock,args.sample)
    else: verify(lock,args.sample,args.canonical,args.report)


if __name__=="__main__":
    main()
