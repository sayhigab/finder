"""Lock metadata-only event cohort; does not fetch image bytes."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

from karoo_sequence import ARCHIVE_SHA,METADATA_SHA,MEMBER
from finder_audit.provenance import stable_digest

LABELS={4:"kudu",5:"gemsbokoryx"}
BASE="https://storage.googleapis.com/public-datasets-lila/snapshot-safari/KAR/KAR_public/"


def rank(mode,key):
    return hashlib.sha256(f"42:{mode}:{key}".encode()).hexdigest(),key


def select(archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_SHA:raise ValueError("Wrong archive")
    with zipfile.ZipFile(archive) as z:
        if z.namelist()!=[MEMBER] or z.getinfo(MEMBER).file_size>64*1024**2:raise ValueError("Unexpected archive")
        raw=z.read(MEMBER)
    if hashlib.sha256(raw).hexdigest()!=METADATA_SHA:raise ValueError("Wrong metadata")
    d=json.loads(raw)
    if {x["id"]:x["name"] for x in d["categories"] if x["id"] in LABELS}!=LABELS:raise ValueError("Label mapping differs")
    by_id={x["id"]:x for x in d["images"]}
    if len(by_id)!=len(d["images"]) or len({x["file_name"] for x in by_id.values()})!=len(by_id):
        raise ValueError("Duplicate image ID or reference")
    events=defaultdict(list); annotations=defaultdict(list); by_group=defaultdict(lambda:defaultdict(list))
    for r in by_id.values():events[r["seq_id"]].append(r)
    for a in d["annotations"]:
        r=by_id[a["image_id"]]
        if a["seq_id"]!=r["seq_id"] or a["location"]!=r["location"]:raise ValueError("Conflicting annotation scope")
        annotations[r["id"]].append(a)
    for seq,frames in events.items():
        if len(frames)!=3:continue
        frames=sorted(frames,key=lambda x:x["frame_num"])
        if [f["frame_num"] for f in frames]!=[1,2,3] or any(f["seq_num_frames"]!=3 for f in frames):continue
        locations={f["location"] for f in frames}
        if len(locations)!=1 or not next(iter(locations)):continue
        if any(f["corrupt"] is not False or type(f["width"]) is not int or type(f["height"]) is not int
               or min(f["width"],f["height"])<1 or f["width"]*f["height"]>40_000_000 for f in frames):continue
        cats=[{a["category_id"] for a in annotations[f["id"]]} for f in frames]
        if not all(len(c)==1 and c==cats[0] for c in cats) or any(a["sequence_level_annotation"] is not True for f in frames for a in annotations[f["id"]]):continue
        label=next(iter(cats[0]))
        if label not in LABELS:continue
        for f in frames:
            name=f["file_name"];p=PurePosixPath(name)
            if (p.is_absolute() or str(p)!=name or ".." in p.parts or not name.startswith("KAR_S1/")
                or p.suffix.casefold() not in (".jpg",".jpeg")):raise ValueError("Unexpected image reference")
        by_group[next(iter(locations))][label].append((seq,frames))
    groups=sorted((g for g,c in by_group.items() if all(len(c[k])>=4 for k in LABELS)),key=lambda g:rank("location",g))
    if len(groups)!=10:raise ValueError("Expected exactly ten supported groups")
    selected=[]
    for i,g in enumerate(groups):
        for label in sorted(LABELS):
            for j,(seq,frames) in enumerate(sorted(by_group[g][label],key=lambda x:rank("event",x[0]))[:4]):
                split=("train" if j<3 else "seen_test") if i<len(groups)//2 else "heldout_test"
                selected.append({"location":g,"event":seq,"label":LABELS[label],"split":split,
                  "frames":[{k:f[k] for k in ("id","file_name","frame_num","width","height")} for f in frames]})
    if dict(Counter(e["split"] for e in selected))!={"train":30,"seen_test":10,"heldout_test":40}:raise ValueError("Support mismatch")
    assert len({e["event"] for e in selected})==80
    assert len({f["id"] for e in selected for f in e["frames"]})==240
    return selected


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    rows=select(a.archive)
    with a.output.open("x",encoding="utf-8") as f:json.dump(rows,f,indent=2);f.write("\n")
    print(json.dumps({"events":dict(Counter(e["split"] for e in rows)), "groups":len({e["location"] for e in rows}),
                     "frames":sum(len(e["frames"]) for e in rows),"selection_sha256":stable_digest(rows),
                     "private_file_sha256":hashlib.sha256(a.output.read_bytes()).hexdigest()},indent=2))
