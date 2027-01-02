"""Frozen selection from pinned NOAA metadata, no media access.
Private source identities are written only to an owner-only output file.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import os
from pathlib import Path
import noaa_presence_metadata as p

PLAN="7e4ff5afd5b117f48ecbd88739d56d325e41c6015422dd25d71059af50a76791"
DOMAIN="finder-noaa-presence-v1"
def canon(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def order(key,obj):
    return hashlib.sha256(canon([DOMAIN,key,obj])).hexdigest(),canon(obj)
def select(root,plan):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:raise ValueError("Wrong frozen plan")
    result=p.audit(root)
    if result["matched_fish_empty_group_counts_sorted"]!=[0,2,23,31,35,40,42,48,52,76]:
        raise ValueError("Unexpected location support")
    images,labels,*_=p.annotations(root)
    groups=defaultdict(lambda:defaultdict(list))
    for im in images.values():
        groups[p.group(im)][labels[im["id"]]].append(im)
    mixed=defaultdict(list)
    for key,class_rows in groups.items():
        if class_rows.get(0) and class_rows.get(1):mixed[key[0]].append(key)
    locations=sorted([loc for loc,rows in mixed.items() if len(rows)>=20],key=lambda x:order("location",x))
    if len(locations)!=8:raise ValueError("Unexpected location count")
    selection=[];split_counts=defaultdict(Counter)
    for i,loc in enumerate(locations):
        split="development" if i<4 else "calibration" if i<6 else "held"
        ordered=sorted(mixed[loc],key=lambda x:order("group",x))
        def add(key,label,kind):
            im=min(groups[key][label],key=lambda x:order("image",x["id"]))
            selection.append({"split":split,"kind":kind,"label":label,"group":key,
                              "id":im["id"],"file":im["file_name"],
                              "width":im["width"],"height":im["height"]})
            split_counts[split][kind+":"+p.CATEGORY[label]]+=1
        for key in ordered[:20]:
            add(key,0,"paired");add(key,1,"paired")
        for key in [key for key in ordered if groups[key].get(2)][:3]:
            add(key,2,"crab_control")
    if len({r["id"] for r in selection})!=len(selection):raise ValueError("Repeated image")
    payload=canon({"schema":"finder-noaa-presence-private-selection-v1","plan_sha256":PLAN,"rows":selection})
    return payload,{"plan_sha256":PLAN,"private_selection_sha256":hashlib.sha256(payload).hexdigest(),
             "location_counts":{"development":4,"calibration":2,"held":2},
             "image_counts":{k:dict(v) for k,v in split_counts.items()},"selected_images":len(selection),
             "photo_pixels_accessed":False,"training_performed":False,"species_validation":False}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path);ap.add_argument("plan",type=Path);ap.add_argument("output",type=Path)
    args=ap.parse_args()
    payload, receipt=select(args.root,args.plan)
    out=args.output
    # Enforce owner-only destination outside any Git tree, not just a
    # path suffix. A symlink or pre-existing non-private file fails.
    parent=out.parent.resolve()
    if any((d/".git").exists() for d in (parent,*parent.parents)):
        raise ValueError("Private selection cannot be stored in a Git repository")
    if out.exists():
        if out.is_symlink() or out.stat().st_mode&0o077 or out.read_bytes()!=payload:
            raise ValueError("Selection already frozen and differs")
    else:
        fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:f.write(payload)
    print(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False))
