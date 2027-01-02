"""New NOAA paired candidate pool, disjoint from all original prefixes."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import os
from pathlib import Path

import noaa_presence_metadata as meta
import noaa_presence_select as prior

PLAN="e38c16a0e2363e38db6fb1e4ede9200bd96d23117ae68dd3f48a329ae358fcfc"
DOMAIN="finder-noaa-presence-v2"
PRIOR_PIN="5a9c24c1afd7176e852f09a67c2ae1dddb6f8ec88d1e3450995e18d236d326f6"

def order(kind,obj):
    return hashlib.sha256(prior.canon([DOMAIN,kind,obj])).hexdigest(),prior.canon(obj)

def select(root,plan,old_plan):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:raise ValueError("Wrong prospective plan")
    old,_=prior.select(root,old_plan)
    if hashlib.sha256(old).hexdigest()!=PRIOR_PIN:raise ValueError("Prior selection changed")
    used={tuple(r["group"])[:2] for r in json.loads(old)["rows"]}
    images,labels,*_=meta.annotations(root)
    groups=defaultdict(lambda:defaultdict(list))
    for im in images.values():
        key=meta.group(im)
        if key[:2] not in used:groups[key][labels[im["id"]]].append(im)
    eligible=defaultdict(list)
    for key,byclass in groups.items():
        if byclass.get(0) and byclass.get(1):eligible[key[0]].append(key)
    if sorted(map(len,eligible.values()))!=[2,3,11,15,19,20,26,32,56]:
        raise ValueError("Unexpected metadata support")
    locations=sorted([loc for loc,g in eligible.items() if len(g)>=8],key=lambda a:order("location",a))
    if len(locations)!=7:raise ValueError("Wrong location count")
    rows=[];counts=defaultdict(Counter)
    for i,loc in enumerate(locations):
        split="development" if i<3 else "calibration" if i<5 else "held"
        for key in sorted(eligible[loc],key=lambda a:order("group",a)):
            for label in (0,1):
                im=min(groups[key][label],key=lambda a:order("image",a["id"]))
                rows.append({"split":split,"kind":"paired","label":label,"group":key,"id":im["id"],
                             "file":im["file_name"],"width":im["width"],"height":im["height"]})
                counts[split][meta.CATEGORY[label]]+=1
    if len(rows)!=358 or len({r["id"] for r in rows})!=358 or any(tuple(r["group"])[:2] in used for r in rows):
        raise ValueError("Unexpected or overlapping candidate pool")
    payload=prior.canon({"schema":"finder-noaa-presence-v2-private-selection-v1","plan_sha256":PLAN,
                        "prior_selection_sha256":PRIOR_PIN,"rows":rows})
    return payload,{"schema":"finder-noaa-presence-v2-candidate-pool-v1","plan_sha256":PLAN,
                    "prior_selection_sha256":PRIOR_PIN,"private_selection_sha256":hashlib.sha256(payload).hexdigest(),
                    "candidates":len(rows),"candidate_groups":179,"anonymous_location_counts":{"development":3,"calibration":2,"held":2},
                    "counts":{k:dict(v) for k,v in counts.items()},"prior_prefix_overlap":0,"photo_pixels_accessed":False,
                    "training_performed":False,"scientific_validation":False}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","old_plan","output"):p.add_argument(name,type=Path)
    a=p.parse_args();raw,receipt=select(a.root,a.plan,a.old_plan)
    target=a.output.parent.resolve()
    if any((d/".git").exists() for d in (target,*target.parents)):
        raise ValueError("Private selection cannot be stored in Git")
    fd=os.open(a.output,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    with os.fdopen(fd,"wb") as f:f.write(raw)
    print(json.dumps(receipt,sort_keys=True,indent=2))
