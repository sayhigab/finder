"""Select the locked Oregon challenge from metadata only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

ZIP_SHA = "0b649fc7ffc90df9c7dc9a8a79dadd3a387e9b7dae9be9ad189beb3ec5dcc5ac"
META_SHA = "975600087fee22bc7f1596db5322c68ddae278df7f2b864c2eb208421cf03c18"
SEED = "finder-oregon-localization-v1"
CATEGORIES = ("douglas squirrel", "black-tailed deer", "townsend's chipmunk",
              "humboldt's flying squirrel", "roosevelt elk", "virginia opossum",
              "black bear", "western spotted skunk", "mountain beaver", "bobcat",
              "gray fox", "northern raccoon", "empty")
PIN = "fe106a352d1ba4380db732ccfca200a7b89a6295301f2dd78c0aaf020d30c725"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n")


def safe_path(path):
    return (isinstance(path,str) and bool(re.fullmatch(r"[A-Za-z0-9_./ -]+",path))
            and not path.startswith("/") and all(p not in ("",".","..") for p in path.split("/"))
            and PurePosixPath(path).suffix.lower() in (".jpg",".jpeg",".png"))


def candidates(data):
    cats={r["id"]:r["name"] for r in data["categories"]}
    anns=defaultdict(list)
    for a in data["annotations"]:
        anns[a["image_id"]].append(a)
    if len({r["id"] for r in data["images"]})!=len(data["images"]):
        raise ValueError("duplicate image ID")
    out=defaultdict(list)
    for im in data["images"]:
        if im["split"]!="test" or im["sequence_level_annotation"] is not False or not im["location"]:
            continue
        a=anns[im["id"]]
        if len(a)!=1:
            continue
        label=cats[a[0]["category_id"]]
        if label not in CATEGORIES:
            continue
        w,h=im["width"],im["height"]
        if type(w) is not int or type(h) is not int or not 0<w*h<=40_000_000 or min(w,h)<=0:
            continue
        box=a[0].get("bbox")
        if label=="empty":
            if box is not None:
                continue
        else:
            if not isinstance(box,list) or len(box)!=4 or any(type(x) not in (int,float) for x in box):
                continue
            x,y,bw,bh=box
            if not (x>=0 and y>=0 and bw>0 and bh>0 and x+bw<=w and y+bh<=h):
                continue
        if not safe_path(im["file_name"]):
            continue
        out[label].append(dict(id=im["id"],location=im["location"],path=im["file_name"],
                               width=w,height=h,bbox=box,label=label,split="test"))
    return out


def choose(data):
    pool=candidates(data); selected=[]; seen=set()
    for label in CATEGORIES:
        def rank(r):
            return hashlib.sha256(json.dumps([SEED,label,r["id"]],separators=(",",":")).encode()).hexdigest()
        quota=18 if label=="empty" else 6
        n=0
        for r in sorted(pool[label],key=lambda r:(rank(r),r["id"])):
            if r["location"] in seen:
                continue
            selected.append(r); seen.add(r["location"]);n+=1
            if n==quota:
                break
    return selected,{k:len(pool[k]) for k in CATEGORIES}


def select(source,out):
    if digest(source)!=ZIP_SHA:
        raise ValueError("source zip changed")
    with zipfile.ZipFile(source) as z:
        raw=z.read("oregon_critters.json")
    if hashlib.sha256(raw).hexdigest()!=META_SHA:
        raise ValueError("source metadata changed")
    rows,counts=choose(json.loads(raw))
    out.mkdir()
    file=out/"selection.json";write(file,rows)
    summary={"source_zip_sha256":ZIP_SHA,"selection_sha256":digest(file),"candidate_counts":counts,
             "selected":dict(Counter(r["label"] for r in rows)),"distinct_locations":len({r["location"] for r in rows})}
    write(out/"summary.json",summary);print(json.dumps(summary,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();select(a.source,a.output)
