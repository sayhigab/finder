"""Conservative duplicate-candidate screen across anonymous locations.
No source IDs or per-image hashes are emitted in the aggregate.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path

from PIL import Image
from finder_audit.source_photo_query_copy_guard import fingerprints, hash_candidate
import noaa_presence_acquire as acq
import noaa_presence_metadata as meta
import noaa_presence_select as select

MODEL_PLAN="8aa7ee1c20dede1d31dc209bc6b47e3a7e73e4ae806f696e04104cd338014553"
BATCH=32

def verified_inputs(root,plan,batches):
    payload,_=select.select(root,plan)
    if hashlib.sha256(payload).hexdigest()!=acq.EXPECTED_SELECTION:
        raise ValueError("Frozen selection mismatch")
    rows=json.loads(payload)["rows"]
    idx,_=meta.archive_index(root)
    paths=[];stored=[]
    for start in range(0,len(rows),BATCH):
        stop=min(start+BATCH,len(rows))
        out=batches/f"batch-{start:03d}-{stop:03d}"
        if out.is_symlink() or not out.is_dir() or out.stat().st_mode&0o077:
            raise ValueError("Missing or unsafe batch")
        manifest,count=acq.verify_prefix(out,rows,idx,start,stop)
        if manifest is None or count!=stop-start:
            raise ValueError("Incomplete batch")
        stored.extend(json.loads(line) for line in manifest.read_text().splitlines())
        paths.extend(out/f"{i:04d}.img" for i in range(start,stop))
    if len(stored)!=len(rows) or len(paths)!=len(rows) or [r["ordinal"] for r in stored]!=list(range(len(rows))):
        raise ValueError("Acquisition incomplete")
    return rows,paths,stored

def exclusions(rows,stored,hashed):
    counts=Counter()
    affected=set()
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            if a["group"][0]==b["group"][0]:continue
            counts["cross_location_pairs"]+=1
            cross=a["split"]!=b["split"]
            counts["cross_split_pairs"]+=cross
            equal=stored[i]["sha256"]==stored[j]["sha256"]
            candidate=hash_candidate(hashed[i],hashed[j])
            if equal or candidate:
                counts["exact_pairs"]+=equal
                counts["hash_candidate_pairs"]+=candidate
                counts["cross_split_candidate_pairs"]+=cross
                affected.add(tuple(a["group"]));affected.add(tuple(b["group"]))
    excluded=[];remaining=Counter()
    for i,row in enumerate(rows):
        if tuple(row["group"]) in affected:excluded.append(i)
        else:remaining[(row["split"],row["kind"],row["label"])]+=1
    return excluded,{"pair_counts":dict(counts),"groups_withheld":len(affected),
                     "images_withheld":len(excluded),
                     "remaining_aggregate":{"/".join(map(str,k)):v for k,v in remaining.items()}}

def run(root,plan,model_plan,batches,output):
    if hashlib.sha256(model_plan.read_bytes()).hexdigest()!=MODEL_PLAN:
        raise ValueError("Wrong frozen model plan")
    rows,paths,stored=verified_inputs(root,plan,batches)
    hashed=[]
    for path,entry in zip(paths,stored):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=entry["sha256"]:raise ValueError("Image changed")
        with Image.open(io.BytesIO(raw)) as im:hashed.append(fingerprints(im.convert("RGB")))
    excluded,aggregate=exclusions(rows,stored,hashed)
    private=json.dumps({"schema":"finder-noaa-private-duplicate-screen-v1",
                        "selection_sha256":acq.EXPECTED_SELECTION,
                        "excluded_ordinals":excluded},sort_keys=True,separators=(",",":")).encode()
    target=output.parent.resolve()
    if any((d/".git").exists() for d in (target,*target.parents)):
        raise ValueError("Private exclusions cannot be placed in Git")
    if output.exists():
        if output.is_symlink() or output.stat().st_mode&0o077 or output.read_bytes()!=private:
            raise ValueError("Private exclusion receipt conflicts")
    else:
        fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"wb") as f:f.write(private)
    return {"schema":"finder-noaa-duplicate-screen-v1","images":len(rows),**aggregate,
            "private_exclusions_sha256":hashlib.sha256(private).hexdigest(),
            "absence_of_candidates_certifies_independence":False,"geometry_exhaustive":False,
            "scientific_validation":False,"training_performed":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","model_plan","batches","output"):p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.model_plan,a.batches,a.output),sort_keys=True,indent=2,allow_nan=False))
