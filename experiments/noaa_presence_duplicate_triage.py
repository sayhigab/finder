"""Separate geometry triage of already-exposed NOAA images, not a new gate."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path

from PIL import Image, ImageOps
from finder_audit import geometric_duplicates as geo
from finder_audit import source_photo_query_copy_guard as guard
import noaa_presence_duplicates as dup
import noaa_presence_select as select

PLAN="3071fc58c063b4005100a5288363d7efdb82b0eb1e9e016db7b72df7358c69dd"

def geometric_match(a,b,cv2,matcher):
    pairs=((a[0],b[0]),(a[0],b[1]),(a[1],b[0]))
    featureless=all(x.descriptors is None or y.descriptors is None for x,y in pairs)
    hit=any(geo.match_features(x,y,cv2,matcher) is not None for x,y in pairs)
    return hit,featureless

def jpeg(im):
    part=io.BytesIO();im.save(part,"JPEG",quality=85);part.seek(0)
    with Image.open(part) as decoded:return decoded.convert("RGB")

def run(root,plan,model_plan,triage_plan,batches,original,excluded_path):
    if hashlib.sha256(triage_plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Wrong frozen triage plan")
    if hashlib.sha256(model_plan.read_bytes()).hexdigest()!=dup.MODEL_PLAN:
        raise ValueError("Wrong frozen model plan")
    original_result=json.loads(original.read_text())
    exclusion_bytes=excluded_path.read_bytes()
    if hashlib.sha256(exclusion_bytes).hexdigest()!=original_result["private_exclusions_sha256"]:
        raise ValueError("Original exclusions mismatch")
    excluded=set(json.loads(exclusion_bytes)["excluded_ordinals"])
    rows,paths,stored=dup.verified_inputs(root,plan,batches)
    cv2=geo._opencv();old_threads=cv2.getNumThreads();cv2.setNumThreads(1)
    detector=cv2.SIFT_create(nfeatures=geo.KEYPOINT_LIMIT)
    matcher=cv2.BFMatcher(cv2.NORM_L2)
    hashes=[];features=[]
    try:
        for i,path in enumerate(paths):
            raw=path.read_bytes()
            if hashlib.sha256(raw).hexdigest()!=stored[i]["sha256"]:raise ValueError("Changed image")
            with Image.open(io.BytesIO(raw)) as source:
                im=source.convert("RGB")
                hashes.append(guard.fingerprints(im))
                features.append(guard.geometry_features(im,cv2,detector))
        _,recheck=dup.exclusions(rows,stored,hashes)
        if (recheck["pair_counts"]!=original_result["pair_counts"] or
            recheck["groups_withheld"]!=original_result["groups_withheld"] or
            recheck["images_withheld"]!=original_result["images_withheld"]):
            raise ValueError("Original hash gate no longer reproducible")
        candidate=[];sample=[]
        for i,a in enumerate(rows):
            for j,b in enumerate(rows[:i]):
                if a["group"][0]==b["group"][0]:continue
                if guard.hash_candidate(hashes[i],hashes[j]):
                    candidate.append((i,j))
                else:
                    sample.append((hashlib.sha256(select.canon(["finder-noaa-geometry-noncandidate-v1",i,j])).hexdigest(),i,j))
        if len(candidate)!=1394 or original_result["pair_counts"].get("exact_pairs")!=0:
            raise ValueError("Unexpected frozen hash candidate count")
        fixed_non=[(i,j) for _,i,j in sorted(sample)[:200]]
        result={}
        for name,pairs in (("hash_candidates",candidate),("hash_noncandidate_sample",fixed_non)):
            counts=Counter()
            for i,j in pairs:
                hit,featureless=geometric_match(features[i],features[j],cv2,matcher)
                cross=rows[i]["split"]!=rows[j]["split"]
                counts["pairs"]+=1
                counts["geometry_candidates"]+=hit
                counts["featureless_pairs"]+=featureless
                counts["cross_split_geometry_candidates"]+=hit and cross
                counts["neither_geometry_nor_featureless"]+=not hit and not featureless
            result[name]=dict(counts)
        controls=defaultdict(Counter)
        control_ids=sorted(range(len(rows)),key=lambda i:hashlib.sha256(select.canon(["finder-noaa-geometry-control-v1",i])).hexdigest())[:20]
        for i in control_ids:
            with Image.open(paths[i]) as source:
                im=source.convert("RGB")
            w,h=im.size
            variants={"mirror_jpeg85":jpeg(ImageOps.mirror(im)),
                      "center_crop_jpeg85":jpeg(im.crop((w//10,h//10,9*w//10,9*h//10)))}
            for name,view in variants.items():
                transformed=guard.geometry_features(view,cv2,detector)
                hit,featureless=geometric_match(features[i],transformed,cv2,matcher)
                counts=controls[name];counts["known_transforms"]+=1
                counts["hash_candidates"]+=guard.hash_candidate(hashes[i],guard.fingerprints(view))
                counts["geometry_candidates"]+=hit
                counts["featureless_pairs"]+=featureless
    finally:
        cv2.setNumThreads(old_threads)
    support=defaultdict(Counter)
    for i,row in enumerate(rows):
        if row["kind"]=="paired" and row["label"]==0:
            support[row["split"]][row["group"][0]]+=0 if i in excluded else 1
    supports={k:sorted(v.values()) for k,v in support.items()}
    return {"schema":"finder-noaa-duplicate-triage-v1","triage_plan_sha256":PLAN,
            "source_images":len(rows),"original_hash_gate_reproduced":True,"geometry":result,
            "synthetic_known_transforms":{k:dict(v) for k,v in controls.items()},
            "remaining_pairs_per_location_sorted":supports,"original_exclusions_changed":False,
            "geometry_absence_certifies_independence":False,"noncandidate_sample_confirmed_negative":False,
            "training_performed":False,"scientific_validation":False,"species_validation":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","model_plan","triage_plan","batches","original","excluded_path"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.model_plan,a.triage_plan,a.batches,a.original,a.excluded_path),
                     sort_keys=True,indent=2,allow_nan=False))
