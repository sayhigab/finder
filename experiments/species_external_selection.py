"""Select a locked, score-independent external Orinoquía challenge."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

from orinoquia_metadata import ARCHIVE_SHA, METADATA_SHA, MEMBER
from species_pilot_selection import digest

TAXONOMY_SHA = "3561ce6c3f23a7349dff63518072092e8ee2c478f262237bcd0a1db6d6aa2005"
SEED = "finder-orinoquia-external-v1"
KNOWN = {"spotted_paca":"cuniculus paca", "south_american_coati":"nasua nasua",
         "tayra":"eira barbara", "ocelot":"leopardus pardalis"}
UNKNOWN = {"black_agouti":"dasyprocta fuliginosa", "giant_anteater":"myrmecophaga tridactyla",
           "lowland_tapir":"tapirus terrestris"}
QUOTAS = {**dict.fromkeys(KNOWN,20), **dict.fromkeys(UNKNOWN,15), "empty":30}


def rank(kind,key):
    return hashlib.sha256(json.dumps([SEED,kind,key],separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def safe_path(path):
    if not isinstance(path,str) or not path or "\\" in path or any(c in path for c in "?#\x00"):
        return False
    p=PurePosixPath(path)
    return (not p.is_absolute() and str(p)==path and ".." not in p.parts and
            p.suffix.lower() in {".jpg",".jpeg",".png"})


def select(data, taxonomy):
    cats = {c["id"]: c["name"] for c in data["categories"]}
    expected={**KNOWN,**UNKNOWN}
    maps=defaultdict(list)
    for row in taxonomy:
        if row["dataset_name"]=="Orinoquia Camera Traps" and row["query"] in expected:
            maps[row["query"]].append((row["taxonomy_level"],row["scientific_name"]))
    if any(maps[k]!=[("species",v)] for k,v in expected.items()):
        raise ValueError("Taxonomy mapping mismatch")
    labels=defaultdict(list)
    for ann in data["annotations"]:
        labels[ann["image_id"]].append(cats[ann["category_id"]] if ann.get("sequence_level_annotation") is False else None)
    seqs=defaultdict(list)
    seen=set()
    for im in data["images"]:
        if im["id"] in seen:
            raise ValueError("Duplicate image ID")
        seen.add(im["id"])
        if im.get("seq_id"):
            seqs[im["seq_id"]].append(im)
    candidates=defaultdict(list)
    for seq,ims in seqs.items():
        ls={tuple(labels[im["id"]]) for im in ims}
        locations={im.get("location") for im in ims}
        if len(ls)!=1 or len(locations)!=1 or None in locations or "" in locations:
            continue
        (label,)=next(iter(ls)) if len(next(iter(ls)))==1 else (None,)
        if label not in QUOTAS or any(not safe_path(im.get("file_name")) for im in ims):
            continue
        declared={im.get("seq_num_frames") for im in ims}
        ordinals={im.get("frame_num") for im in ims}
        if declared!={len(ims)} or len(ordinals)!=len(ims) or any(type(v) is not int for v in ordinals):
            continue
        if ordinals not in (set(range(len(ims))),set(range(1,len(ims)+1))):
            continue
        im=min(ims,key=lambda x:(rank("frame",x["id"]),x["id"]))
        candidates[label].append({"id":im["id"],"event":seq,"location":im["location"],
            "path":im["file_name"],"category":label,"label":expected.get(label,"empty")})
    selected=[]
    for category,quota in QUOTAS.items():
        counts=Counter()
        cohort=[]
        for row in sorted(candidates[category],key=lambda r:(rank("event",r["event"]),r["event"])):
            if counts[row["location"]]>=3:
                continue
            counts[row["location"]]+=1
            cohort.append(row)
            if len(cohort)==quota:
                break
        if len(cohort)!=quota:
            raise ValueError(f"Insufficient events for {category}: {len(cohort)} / {quota}")
        selected.extend(cohort)
    if len({r["path"] for r in selected})!=len(selected):
        raise ValueError("Repeated selected filename")
    return selected


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("archive","taxonomy","output"):
        p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    if digest(a.archive)!=ARCHIVE_SHA or digest(a.taxonomy)!=TAXONOMY_SHA:
        raise ValueError("Source hash mismatch")
    with zipfile.ZipFile(a.archive) as z:
        if z.namelist()!=[MEMBER]:
            raise ValueError("Unexpected metadata archive")
        raw=z.read(MEMBER)
    if hashlib.sha256(raw).hexdigest()!=METADATA_SHA:
        raise ValueError("Metadata hash mismatch")
    with a.taxonomy.open(encoding="utf-8",newline="") as f:
        rows=select(json.loads(raw),csv.DictReader(f))
    a.output.mkdir(parents=True,exist_ok=False)
    selection=a.output/"selection.json"
    selection.write_text(json.dumps(rows,sort_keys=True,indent=2)+"\n")
    summary={"selection_sha256":digest(selection),"source_archive_sha256":ARCHIVE_SHA,
             "taxonomy_sha256":TAXONOMY_SHA,"selected":dict(Counter(r["category"] for r in rows)),
             "locations_per_category":{k:len({r["location"] for r in rows if r["category"]==k}) for k in QUOTAS},
             "locations":len({r["location"] for r in rows}),"events":len({r["event"] for r in rows}),
             "status":"locked_before_media_or_predictions"}
    (a.output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    main()
