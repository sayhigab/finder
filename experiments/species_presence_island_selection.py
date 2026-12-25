"""Metadata-only selection of paired mammal/empty locations from Island Conservation."""
import argparse
import bisect
from collections import Counter, defaultdict
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

from species_pilot_selection import digest, valid_box

ARCHIVE_SHA="da2e3506bd7f15a5385dd36c022105aeb7421195f83dfab87e92eecac6e7ac95"
INNER_SHA="f382780d3dbec9ab98b478bd4720c013bed64b05fd9d2f033ef364b065b4463a"
MEMBER="island_conservation_camera_traps_1.02.json"
SEED="finder-presence-island-v1"
MAMMALS={"cow","donkey","cat","dog","rat","rabbit","coati","seal","goat","pig"}
LOW=timedelta(minutes=30); HIGH=timedelta(hours=2)


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED,*fields],separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def safe_path(value):
    p=PurePosixPath(value)
    return not p.is_absolute() and p.as_posix()==value and "\\" not in value and ".." not in p.parts and p.suffix.lower()==".jpg"


def pair_location(animals,blanks):
    blanks=sorted(blanks,key=lambda x:(x[0],rank("empty",x[1]["image_id"])))
    times=[t for t,r in blanks]
    for timestamp,animal in sorted(animals,key=lambda x:rank("animal",x[1]["image_id"])):
        left=blanks[bisect.bisect_left(times,timestamp-HIGH):bisect.bisect_right(times,timestamp-LOW)]
        right=blanks[bisect.bisect_left(times,timestamp+LOW):bisect.bisect_right(times,timestamp+HIGH)]
        if left or right:
            blank=min(left+right,key=lambda x:rank("empty",x[1]["image_id"]))[1]
            return [animal,blank]
    return []


def select(d):
    cats={r["id"]:r["name"] for r in d["categories"]}
    by_image=defaultdict(list)
    for a in d["annotations"]:
        by_image[a["image_id"]].append(a)
    animal,empty=defaultdict(list),defaultdict(list)
    seen=set()
    for im in d["images"]:
        iid=im["id"]
        if iid in seen:
            raise ValueError("Repeated image ID")
        seen.add(iid)
        try:
            timestamp=datetime.fromisoformat(im["datetime"])
        except (ValueError,TypeError):
            continue
        if timestamp.tzinfo is not None or not im["location"] or not safe_path(im["file_name"]) or im["width"]<=0 or im["height"]<=0:
            continue
        anns=by_image[iid]
        if len(anns)!=1:
            continue
        ann=anns[0]
        label=cats[ann["category_id"]]
        box=ann.get("bbox")
        r={"image_id":iid,"location":im["location"],"label":label,"path":im["file_name"],
           "width":im["width"],"height":im["height"],"bbox":box,"split":"external",
           "timestamp":timestamp.isoformat(sep=" ")}
        if label=="empty" and box is None:
            empty[r["location"]].append((timestamp,r))
        elif label in MAMMALS and valid_box(box,r["width"],r["height"]):
            animal[r["location"]].append((timestamp,r))
    rows=[]
    for loc in sorted(animal.keys()&empty.keys(),key=lambda l:rank("location",l)):
        rows.extend(pair_location(animal[loc],empty[loc]))
    for f in ("image_id","path"):
        if len({r[f] for r in rows})!=len(rows):
            raise ValueError("Repeated "+f)
    return rows,{"animal_locations":len(animal),"empty_locations":len(empty),
                 "overlap_locations":len(animal.keys()&empty.keys()),"selected_pairs":len(rows)//2,
                 "animal_labels":dict(Counter(r["label"] for r in rows if r["label"]!="empty"))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if digest(a.metadata)!=ARCHIVE_SHA:
        raise ValueError("Archive hash mismatch")
    with zipfile.ZipFile(a.metadata) as z:
        if z.namelist()!=[MEMBER] or z.getinfo(MEMBER).file_size!=73580239:
            raise ValueError("Unexpected metadata structure")
        raw=z.read(MEMBER)
        if hashlib.sha256(raw).hexdigest()!=INNER_SHA:
            raise ValueError("Metadata hash mismatch")
    rows,summary=select(json.loads(raw))
    a.output.mkdir()
    f=a.output/"selection.json"
    f.write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    summary.update({"selection_sha256":digest(f),"seed":SEED,"archive_sha256":ARCHIVE_SHA,"metadata_sha256":INNER_SHA})
    (a.output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    main()
