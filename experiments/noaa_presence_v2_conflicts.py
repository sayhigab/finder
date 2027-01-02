"""Prospective conflict-aware selection; no model features or predictions."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from finder_audit.source_photo_query_copy_guard import fingerprints,hash_candidate
import noaa_presence_acquire as acq
import noaa_presence_metadata as meta
import noaa_presence_v2_acquire as v2
import noaa_presence_v2_select as selection

def verified_inputs(root,plan,old_plan,batches):
    rows=v2.rows(root,plan,old_plan)
    index,_=meta.archive_index(root);paths=[];stored=[]
    for start in range(0,len(rows),64):
        stop=min(start+64,len(rows));out=batches/f"batch-{start:03d}-{stop:03d}"
        if out.is_symlink() or not out.is_dir() or out.stat().st_mode&0o077:
            raise ValueError("Missing or unsafe batch")
        manifest,count=acq.verify_prefix(out,rows,index,start,stop)
        if manifest is None or count!=stop-start:raise ValueError("Incomplete batch")
        stored.extend(json.loads(line) for line in manifest.read_text().splitlines())
        paths.extend(out/f"{i:04d}.img" for i in range(start,stop))
    if [r["ordinal"] for r in stored]!=list(range(len(rows))):raise ValueError("Invalid acquisition order")
    return rows,paths,stored

def conflict_graph(rows,stored,hashes):
    groups=defaultdict(list)
    for i,row in enumerate(rows):groups[tuple(row["group"])].append(i)
    keys=sorted(groups,key=lambda k:selection.order("group",k))
    indices={key:i for i,key in enumerate(keys)}
    group_for={i:indices[key] for key,ids in groups.items() for i in ids}
    invalid=set()
    for key,ids in groups.items():
        if len(ids)!=2 or sorted(rows[i]["label"] for i in ids)!=[0,1]:
            raise ValueError("Invalid paired group")
        if stored[ids[0]]["sha256"]==stored[ids[1]]["sha256"]:invalid.add(indices[key])
    edges=set();counts=Counter()
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            ga,gb=group_for[i],group_for[j]
            if ga==gb:continue
            exact=stored[i]["sha256"]==stored[j]["sha256"]
            cross=a["group"][0]!=b["group"][0]
            hashed=cross and hash_candidate(hashes[i],hashes[j])
            counts["cross_location_image_pairs"]+=cross
            counts["exact_image_pairs"]+=exact
            counts["cross_location_hash_candidate_pairs"]+=hashed
            if exact or hashed:edges.add(tuple(sorted((ga,gb))))
    return keys,groups,edges,invalid,dict(counts)

def solve_quota(keys,edges,invalid,quotas=(11,10,9,8),seconds=90):
    # Import is explicit and optional. No installation/fallback.
    import scipy
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import coo_matrix
    locations=defaultdict(list)
    for i,key in enumerate(keys):locations[key[0]].append(i)
    # Single frozen row ordering: input keys are hash-sorted.
    loc_groups=list(locations.values())
    row=[];col=[];data=[]
    for r,ids in enumerate(loc_groups):
        for i in ids:row.append(r);col.append(i);data.append(1.)
    for k,(i,j) in enumerate(sorted(edges),len(loc_groups)):
        row.extend((k,k));col.extend((i,j));data.extend((1.,1.))
    matrix=coo_matrix((data,(row,col)),shape=(len(loc_groups)+len(edges),len(keys))).tocsc()
    upper=np.ones(len(keys));upper[list(invalid)]=0.
    result_log=[]
    for q in quotas:
        lb=np.concatenate((np.full(len(loc_groups),q),np.full(len(edges),-np.inf)))
        ub=np.concatenate((np.full(len(loc_groups),q),np.ones(len(edges))))
        result=milp(np.arange(1,len(keys)+1,dtype=float),integrality=np.ones(len(keys)),
                    bounds=Bounds(np.zeros(len(keys)),upper),
                    constraints=LinearConstraint(matrix,lb,ub),options={"time_limit":seconds,"mip_rel_gap":0.0})
        status=int(result.status)
        result_log.append({"quota":q,"status":status,"optimal":status==0,"infeasible_proven":status==2})
        print(f"Quota {q}: solver status {status}",file=sys.stderr,flush=True)
        if status==0 and result.x is not None:
            # Exact post-solver check, not trusting numerical feasibility.
            rounded=np.rint(result.x)
            if not np.isfinite(result.x).all() or np.max(np.abs(result.x-rounded))>1e-6 or not set(np.unique(rounded))<={0.,1.}:
                raise ValueError("Non-binary solver output")
            chosen={i for i,x in enumerate(rounded) if x==1.}
            if chosen&invalid or any(i in chosen and j in chosen for i,j in edges):
                raise ValueError("Conflict constraint failed")
            if any(sum(i in chosen for i in ids)!=q for ids in loc_groups):
                raise ValueError("Location quota failed")
            return chosen,{"quota":q,"larger_quotas_proven_infeasible":all(x["infeasible_proven"] for x in result_log[:-1]),
                           "attempts":result_log,"scipy":scipy.__version__}
        if status in (3,4):raise ValueError("Unexpected solver failure")
    return set(),{"quota":None,"attempts":result_log,"scipy":scipy.__version__}

def run(root,plan,old_plan,batches,out):
    rows,paths,stored=verified_inputs(root,plan,old_plan,batches)
    hashes=[]
    for i,path in enumerate(paths):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=stored[i]["sha256"]:raise ValueError("Image changed")
        with Image.open(io.BytesIO(raw)) as im:hashes.append(fingerprints(im.convert("RGB")))
    keys,groups,edges,invalid,counts=conflict_graph(rows,stored,hashes)
    if len(keys)!=179 or len({k[0] for k in keys})!=7:raise ValueError("Unexpected group coverage")
    print(f"Graph ready: {len(keys)} groups, {len(edges)} conflicts",file=sys.stderr,flush=True)
    chosen,solver=solve_quota(keys,edges,invalid)
    ordinals=sorted(i for g in chosen for i in groups[keys[g]])
    selected=Counter((rows[i]["split"],rows[i]["label"]) for i in ordinals)
    payload=selection.prior.canon({"schema":"finder-noaa-v2-private-curated-selection-v1",
         "candidate_selection_sha256":v2.EXPECTED_SELECTION,"plan_sha256":selection.PLAN,
         "ordinals":ordinals})
    if out.parent.is_symlink() or any((d/".git").exists() for d in (out.parent.resolve(),*out.parent.resolve().parents)):
        raise ValueError("Private selection cannot be in Git")
    if out.exists():
        if out.is_symlink() or out.stat().st_mode&0o077 or out.read_bytes()!=payload:raise ValueError("Curated selection conflict")
    else:
        fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,"wb") as f:f.write(payload)
    return {"schema":"finder-noaa-v2-conflict-graph-dev-v1","plan_sha256":selection.PLAN,
            "candidate_images":len(rows),"candidate_groups":len(keys),"group_conflicts":len(edges),
            "invalid_exact_within_group":len(invalid),"pair_counts":counts,"solver":solver,
            "selected_groups":len(chosen),"selected_images":len(ordinals),
            "split_counts":{f"{k[0]}/{k[1]}":v for k,v in selected.items()},
            "private_curated_selection_sha256":hashlib.sha256(payload).hexdigest(),
            "selection_could_favor_distinctive_images":True,"independence_certified":False,
            "training_performed":False,"scientific_validation":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","old_plan","batches","out"):p.add_argument(name,type=Path)
    a=p.parse_args();print(json.dumps(run(a.root,a.plan,a.old_plan,a.batches,a.out),sort_keys=True,indent=2))
