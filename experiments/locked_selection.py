"""Metadata-only selection under CONFIRMATORY_PROTOCOL.md; no image reads."""
import argparse
import hashlib
import json
import random
from collections import defaultdict, Counter
from pathlib import Path

EXCLUDED = {"33", "43", "108", "40", "46", "78"}
LABELS = {1: "opossum", 3: "raccoon"}
SEED = 42

def select(data, splits, quota=20, train_quota=15):
    if not 0 < train_quota < quota:
        raise ValueError("Require 0 < train_quota < quota")
    split_groups = {name:set(splits[name]) - EXCLUDED for name in ("train","val")}
    if split_groups["train"] & split_groups["val"]:
        raise ValueError("Declared camera group overlap")
    images={i["id"]:i for i in data["images"]}
    anns=defaultdict(list)
    for a in data["annotations"]:
        anns[a["image_id"]].append(a)
    pools=defaultdict(dict)
    for image_id,aa in sorted(anns.items()):
        if len(aa)!=1 or aa[0]["category_id"] not in LABELS:
            continue
        im=images[image_id]
        group=im["location"]
        if group not in split_groups["train"] | split_groups["val"] or not im.get("seq_id"):
            continue
        x,y,w,h=aa[0]["bbox"]
        if min(w,h)<30 or x<0 or y<0 or x+w>im["width"]+1 or y+h>im["height"]+1:
            continue
        pools[group,aa[0]["category_id"]].setdefault(im["seq_id"],(im,aa[0]))
    rng=random.Random(SEED)
    selected=[]
    counts={}
    used_sequences=set()
    for split,groups in split_groups.items():
        counts[split]={"eligible":0,"ineligible":0}
        for group in sorted(groups):
            if any(len(pools[group,label])<quota for label in LABELS):
                counts[split]["ineligible"]+=1
                continue
            counts[split]["eligible"]+=1
            for label in LABELS:
                pool=list(pools[group,label].values())
                rng.shuffle(pool)
                remaining=[(im,a) for im,a in pool if im["seq_id"] not in used_sequences]
                if len(remaining)<quota:
                    raise ValueError("Global sequence disjointness makes quota infeasible; protocol incomplete")
                for j,(im,a) in enumerate(remaining[:quota]):
                    used_sequences.add(im["seq_id"])
                    role=("train" if j<train_quota else "seen_test") if split=="train" else "heldout_test"
                    selected.append({"image_id":im["id"],"file_name":im["file_name"],"group":group,
                                     "sequence":im["seq_id"],"label":LABELS[label],"role":role,
                                     "bbox":a["bbox"],"width":im["width"],"height":im["height"],
                                     "rights_holder":im.get("rights_holder")})
    return selected, counts

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--metadata",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    if args.output.exists():
        p.error("Choose a new path for private selection metadata")
    files={name:(args.metadata/name).read_bytes() for name in ("boxes.json","splits.json")}
    rows,counts=select(json.loads(files["boxes.json"]),json.loads(files["splits.json"])["splits"])
    if counts["train"]["eligible"]!=5 or counts["val"]["eligible"]!=5 or len(rows)!=400:
        raise ValueError("Metadata eligibility differs from locked protocol; do not change criteria silently")
    result={"seed":SEED,"source_sha256":{n:hashlib.sha256(b).hexdigest() for n,b in files.items()},
            "eligibility_counts":counts,"selected":rows}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as handle:
        json.dump(result,handle,indent=2)
    print("Metadata selection completed; no test images accessed.")
    print("Sample counts:",dict(Counter(r["role"] for r in rows)))
    print("Groups:",counts)

if __name__=="__main__": main()
