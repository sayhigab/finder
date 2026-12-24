"""Prepare and verify the fixed SWG import compatibility check.

All individual IDs, paths, photos, sheets, and review decisions stay private.
This script never marks images reviewed automatically.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from fractions import Fraction
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path
from urllib.error import HTTPError
import zipfile

from PIL import Image, ImageDraw
from swg_selection import ARCHIVE_SHA256, COHORT_SHA256, MEMBER, LABELS, select, selection_digest
from swg_materialize import fetch_bytes

SUBSET_SHA = "969d129de6decf4d1c928b680ea1009916b3da536932039958583dbd8e137439"
COMPACT_SHA = "e696d22489db6a17c7b8e22117872d8cf61631f393266dff90b093359c5b20d9"


def prepare(archive, out):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_SHA256:
        raise ValueError("Incorrect source archive")
    with zipfile.ZipFile(archive) as z:
        data=json.loads(z.read(MEMBER))
    compact=json.dumps(data,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
    if json.loads(compact)!=data or hashlib.sha256(compact).hexdigest()!=COMPACT_SHA:
        raise ValueError("Unexpected metadata representation")
    original=select(data)
    if selection_digest(original)!=COHORT_SHA256:
        raise ValueError("Incorrect locked selection")
    picked=[]
    for role in ("train","heldout_test"):
        groups=list(dict.fromkeys(r["group"] for r in original if r["role"]==role))[:3]
        for group in groups:
            for label in sorted(LABELS.values()):
                picked.append(next(r for r in original if r["role"]==role and r["group"]==group and r["label"]==label))
    if len(picked)!=12 or len({r["sequence"] for r in picked})!=12 or selection_digest(picked)!=SUBSET_SHA:
        raise ValueError("Unexpected subset")
    selection={"selection_sha256":selection_digest(picked),"rows":picked}
    (out/"metadata.json").write_bytes(compact)
    (out/"fixed-selection.json").write_text(json.dumps(selection,indent=2))
    known={r["group"] for r in original if r["role"]=="train"}
    with (out/"splits.csv").open("w",newline="") as f:
        w=csv.writer(f);w.writerow(("image_id","split"))
        w.writerows((i["id"],"train" if i.get("location") in known else "test") for i in data["images"])
    print(json.dumps({"selection_sha256":selection["selection_sha256"],"rows":12,
                      "source_records":len(data["images"])}))


def download(out):
    selection=json.loads((out/"fixed-selection.json").read_text())
    rows=selection["rows"]
    if selection_digest(rows)!=SUBSET_SHA or selection["selection_sha256"]!=SUBSET_SHA or len(rows)!=12:
        raise ValueError("Private selection digest mismatch")
    local=out/"local";local.mkdir(exist_ok=False)
    def one(pair):
        i,row=pair
        try:
            raw=fetch_bytes(row["file_name"])
            with Image.open(BytesIO(raw)) as im:
                fmt=im.format
                if fmt not in ("JPEG","PNG","MPO"):
                    return {"index":i,"state":"unsupported_format","format":fmt}
                if fmt!="MPO" and (getattr(im,"n_frames",1)!=1 or im.getexif().get(274,1)!=1):
                    return {"index":i,"state":"unsupported_orientation_or_frames","format":fmt}
                if im.size!=(row["width"],row["height"]):
                    return {"index":i,"state":"dimension_mismatch","format":fmt}
                im.load()
                x,y,w,h=map(lambda v:Fraction(str(v)),row["bbox"])
                if min(x,y)<0 or min(w,h)<=0 or x+w>im.width or y+h>im.height:
                    return {"index":i,"state":"invalid_geometry","format":fmt}
                thumb=im.convert("RGB");thumb.thumbnail((430,260))
                sx,sy=thumb.width/im.width,thumb.height/im.height
                ImageDraw.Draw(thumb).rectangle((float(x)*sx,float(y)*sy,float(x+w)*sx,float(y+h)*sy),outline="yellow",width=3)
                thumb.save(out/f"review-{i:02d}.png")
            name=f"sample-{i:02d}.png" if fmt=="PNG" else f"sample-{i:02d}.jpg"
            (local/name).write_bytes(raw)
            return {"index":i,"state":"unsupported_format" if fmt=="MPO" else "review_pending",
                    "format":fmt,"name":name,"sha256":hashlib.sha256(raw).hexdigest()}
        except HTTPError as e:
            return {"index":i,"state":f"http_{e.code}"}
        except (OSError,ValueError) as e:
            return {"index":i,"state":"decode_or_geometry_error"}
    with ThreadPoolExecutor(max_workers=4) as pool:
        outcomes=list(pool.map(one,enumerate(rows,1)))
    (out/"download-private.json").write_text(json.dumps(outcomes,indent=2))
    pending=[r for r in outcomes if "name" in r]
    if pending:
        sheet=Image.new("RGB",(900,300*math.ceil(len(pending)/2)),"#202020")
        draw=ImageDraw.Draw(sheet)
        for j,r in enumerate(pending):
            crop=Image.open(out/f"review-{r['index']:02d}.png")
            x,y=(j%2)*450,(j//2)*300
            draw.text((x+6,y+5),f"{r['index']:02d}: {rows[r['index']-1]['label']} ({r['format']})",fill="white")
            sheet.paste(crop,(x+6,y+24))
        sheet.save(out/"review-private.png")
    # Unsupported source files are retained separately only for the explicit
    # negative import test; do not include them in the reviewed map.
    print(json.dumps({"states":dict(Counter(r["state"] for r in outcomes)),
                      "formats":dict(Counter(r.get("format","unavailable") for r in outcomes))}))


def verify(out, run, review_map=None, allow_mpo=False):
    selected=json.loads((out/"fixed-selection.json").read_text())["rows"]
    files={r["name"]:r for r in json.loads((out/"download-private.json").read_text())
           if r["state"]=="review_pending" or (allow_mpo and r.get("format")=="MPO" and "name" in r)}
    with (review_map or out/"reviewed.csv").open(newline="") as f:
        reviewed=list(csv.DictReader(f))
    by_id={str(r["image_id"]):r for r in selected}
    expected=[]
    for review in sorted(reviewed,key=lambda r:r["image_id"]):
        row=by_id[review["image_id"]];item=files[review["image"]]
        assert item["index"]==selected.index(row)+1
        raw=(out/"local"/item["name"]).read_bytes();assert hashlib.sha256(raw).hexdigest()==item["sha256"]
        x,y,w,h=map(lambda v:Fraction(str(v)),row["bbox"])
        expected.append((row,raw,(math.floor(x),math.floor(y),math.ceil(x+w),math.ceil(y+h))))
    with (run/"dataset/manifest.csv").open(newline="") as f:
        actual=list(csv.DictReader(f))
    assert len(actual)==len(expected)
    group_map,sequence_map={},{}
    counts, formats=Counter(), Counter()
    for record,(row,raw,box) in zip(actual,expected):
        assert record["label"]==row["label"] and record["split"]==("train" if row["role"]=="train" else "test")
        assert tuple(int(record[k]) for k in ("x0","y0","x1","y1"))==box
        path=run/"dataset"/record["image"]
        assert path.read_bytes()==raw
        # Separate decoder calls establish that analysis opens the same primary
        # raster after import, not the smaller embedded image.
        with Image.open(BytesIO(raw)) as src, Image.open(path) as dst:
            assert src.tell()==dst.tell()==0
            assert src.size==dst.size==(row["width"],row["height"])
            assert hashlib.sha256(src.convert("RGB").tobytes()).digest()==hashlib.sha256(dst.convert("RGB").tobytes()).digest()
            formats[src.format]+=1
        assert group_map.setdefault(row["group"],record["group"])==record["group"]
        assert sequence_map.setdefault(row["sequence"],record["sequence"])==record["sequence"]
        counts[record["split"]]+=1
    assert len(set(group_map.values()))==len(group_map) and len(set(sequence_map.values()))==len(sequence_map)
    print(json.dumps({"verified_rows":len(actual),"splits":dict(counts),"groups":len(group_map),"sequences":len(sequence_map),"formats":dict(formats)}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("prepare","download","verify"))
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--archive",type=Path)
    p.add_argument("--run",type=Path)
    p.add_argument("--review-map",type=Path)
    p.add_argument("--allow-mpo",action="store_true",help="Verify an explicitly reviewed MPO map; never approve images")
    a=p.parse_args()
    if a.stage=="prepare": prepare(a.archive,a.output)
    elif a.stage=="download": download(a.output)
    else: verify(a.output,a.run,a.review_map,a.allow_mpo)
