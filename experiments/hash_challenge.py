"""Exploratory comparison of fixed dHash/pHash distance on known transforms.

Positive pairs are derived from one source image. Reviewed negative challenge
pairs were selected by dHash in the earlier study, so they are not representative
of all negatives. No population precision/recall is claimed; no thresholds
are tuned and no sample is removed. No image IDs or bytes are exported.
"""
import argparse
import io
import json
from collections import Counter,defaultdict
from pathlib import Path
import random
from PIL import Image,ImageEnhance
from finder_audit.core import load_manifest,image
from finder_audit.near_duplicates import difference_hash,perceptual_hash,perceptual_candidates

THRESHOLD=6

def transforms(im):
    w,h=im.size
    jpeg=io.BytesIO()
    im.save(jpeg,format="JPEG",quality=40)
    jpeg.seek(0)
    with Image.open(jpeg) as recoded:
        jpeg_image=recoded.convert("RGB")
    return {"resize_half":im.resize((max(1,w//2),max(1,h//2)),Image.Resampling.LANCZOS),
            "jpeg_quality_40":jpeg_image,
            "brightness_80pct":ImageEnhance.Brightness(im).enhance(.8),
            "crop_5pct_edges":im.crop((int(.05*w),int(.05*h),max(int(.05*w)+1,int(.95*w)),max(int(.05*h)+1,int(.95*h))))}

def distances(a,b):
    return (difference_hash(a)^difference_hash(b)).bit_count(),(perceptual_hash(a)^perceptual_hash(b)).bit_count()

def count(pairs):
    n=len(pairs)
    return {"n":n,"dhash_hits":sum(d<=THRESHOLD for d,p in pairs),
            "phash_hits":sum(p<=THRESHOLD for d,p in pairs),
            "both_hits":sum(d<=THRESHOLD and p<=THRESHOLD for d,p in pairs)}

def experiment(pilot,locked,review):
    groups=defaultdict(list)
    for sample in pilot: groups[sample.group].append(sample)
    rng=random.Random(42)
    positives=defaultdict(list)
    for group in sorted(groups):
        if len(groups[group])<5: raise ValueError("Insufficient pilot source images")
        for s in rng.sample(groups[group],5):
            source=image(s)
            for name,derived in transforms(source).items():
                positives[name].append(distances(source,derived))
    negative=[];same_camera=[]
    pairs=review["selected_review_pairs"]
    if review["reviewed_candidate_count"]!=len(pairs): raise ValueError("Review was incomplete")
    for pair in pairs:
        a,b=locked[pair["first_sample"]-1],locked[pair["second_sample"]-1]
        scores=distances(image(a),image(b))
        if a.group!=b.group: negative.append(scores)
        else: same_camera.append(scores)
    a=perceptual_candidates(locked,threshold=THRESHOLD,max_matches=80_000,rank_secondary=True)
    b=perceptual_candidates(locked,threshold=THRESHOLD,max_matches=80_000,method="phash")
    if not a["search_complete"] or not b["search_complete"]: raise ValueError("Challenge scan incomplete")
    edges=lambda r:{(p["first_sample"],p["second_sample"]) for p in r["candidates"]}
    return {"threshold":THRESHOLD,"seed":42,"positive_transforms":{t:count(v) for t,v in positives.items()},
            "all_positive_transforms":count([s for v in positives.values() for s in v]),
            "reviewed_cross_camera_distinct_challenge":count(negative),
            "same_camera_reviewed_challenge_unlabeled":count(same_camera),
            "locked_cohort_candidate_counts":{"dhash":len(edges(a)),"phash":len(edges(b)),
                "intersection":len(edges(a)&edges(b)),"union":len(edges(a)|edges(b))},
            "limitations":"Positive transforms are known variants of the same pilot image; hard cross-camera negative pairs are manually reviewed and dHash-selected. This is a biased challenge, not an unbiased estimate of precision/recall."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--pilot",required=True,type=Path)
    p.add_argument("--locked",required=True,type=Path)
    p.add_argument("--review",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    result=experiment(load_manifest(args.pilot),load_manifest(args.locked),json.loads(args.review.read_text()))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))

if __name__=="__main__": main()
