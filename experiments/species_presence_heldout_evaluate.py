"""Evaluate the frozen presence head, after exact historical review recovery."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image
from scipy.stats import beta
from finder_audit.species_engine import encoder
from finder_audit.species_gate import load_presence
from species_gate_media import screen
from species_gate_matched import load_manifest
from species_presence_train import pair_rows, without_duplicates
from species_pilot_media import inspect_image
from species_pilot_selection import digest
from species_presence_heldout_media import PIN,load

HEAD_SHA="fca3759491b2e29f1f5c829a092b9de200ba88f5fda691f12787afa3f83c3885"
MATCHED_PIN="7a97fb97bf1516f60ac6e1d711708b63c6e16be00140ac82c78569bd923c2677"
REVIEW_PIN="462b3abfac816639061fbcab7cbc540b14ccb655288ed42a9bbbaf1b437915f0"
TRAIN_REVIEW_PIN="83e611b9cc17fd8b04fcb59bed311e57195cd6123f1e20fad80d7abd52660940"
CUTS=(.5,.8,.9,.95)
ACCEPT=("visible_annotated_animal_no_person","visible_empty_no_person")
DECISIONS=set(ACCEPT)|{"unclear_or_obscured","possible_label_mismatch","multiple_animals","person_or_privacy_concern","unavailable"}


def upper95(k,n):
    if not 0<=k<=n or n<=0:
        raise ValueError("Invalid binomial count")
    return 1.0 if k==n else float(beta.ppf(.95,k+1,n-k))


def metrics(pairs):
    if not pairs:
        return {"n_pairs":0,"status":"no_eligible_pairs"}
    x=np.asarray(pairs,dtype=float)
    if x.ndim!=2 or x.shape[1]!=2 or not np.isfinite(x).all() or (x<0).any() or (x>1).any():
        raise ValueError("Invalid score pairs")
    n=len(x)
    cuts={}
    for cutoff in CUTS:
        tp,fp=(int(v) for v in (x>=cutoff).sum(axis=0))
        cuts[str(cutoff)]={"true_positive":tp,"false_positive":fp,
                          "animal_recall":tp/n,"empty_false_positive_rate":fp/n,
                          "fp_one_sided_95_upper":upper95(fp,n)}
    return {"n_pairs":n,"status":"exploratory" if n<29 else "descriptive",
            "paired_ranking_correct":int((x[:,0]>x[:,1]).sum()),
            "paired_ranking_accuracy":float((x[:,0]>x[:,1]).mean()),
            "ties":int((x[:,0]==x[:,1]).sum()),"cutoffs":cuts,
            "always_animal":{"animal_recall":1,"empty_false_positive_rate":1},
            "always_empty":{"animal_recall":0,"empty_false_positive_rate":0}}


def low_chroma(path):
    with Image.open(path) as image:
        rgb=np.asarray(image.convert("RGB"),dtype=np.float32)
    y=int(.12*len(rgb))
    middle=rgb[y:len(rgb)-y]
    return float(np.ptp(middle,axis=2).mean())<3


def review_pairs(rows,evidence,decisions,excluded):
    if len(rows)!=len(evidence) or len(rows)!=len(decisions) or len(rows)%2:
        raise ValueError("Incomplete review")
    if any(d not in DECISIONS for d in decisions):
        raise ValueError("Unknown decision")
    for i,(row,ev,d) in enumerate(zip(rows,evidence,decisions),1):
        if ev.get("ordinal")!=i or ("hashes" not in ev)!=(d=="unavailable"):
            raise ValueError("Availability/ordinal mismatch")
        if d in ACCEPT and d!=ACCEPT[int(row["label"]=="empty")]:
            raise ValueError("Review category mismatch")
    return [i for i in range(0,len(rows),2) if
            tuple(decisions[i:i+2])==ACCEPT and not ({i+1,i+2}&excluded)]


def training(manifest,matched_media,train_media,head_payload):
    data=load_manifest(manifest,MATCHED_PIN)
    rv=matched_media/"review.json"
    hv=matched_media/"hashes.json"
    if digest(rv)!=REVIEW_PIN or digest(train_media/"private-train-review.json")!=TRAIN_REVIEW_PIN:
        raise ValueError("Historical review changed")
    review=json.loads(rv.read_text())
    if review["hashes_sha256"]!=digest(hv):
        raise ValueError("Historical media changed")
    hashes=json.loads(hv.read_text())["photo_hashes"]
    pairs=pair_rows(data["animals"],data["blanks"],review["photo_decisions"])
    pathpairs=[]; hashpairs=[]
    for a,b,i in pairs:
        ap=train_media/"photos"/f'{a["prior_ordinal"]:04d}.jpg'
        bp=matched_media/"photos"/f"{i+1:04d}.jpg"
        h=(inspect_image(ap,a),inspect_image(bp,b))
        if h!=(a["prior_hash"], hashes[i]):
            raise ValueError("Historical pair bytes changed")
        pathpairs.append((ap,bp)); hashpairs.append(h)
    keep=without_duplicates(pairs,hashpairs)
    ids=[(pairs[i][0]["prior_ordinal"],pairs[i][2]+1) for i in keep]
    sha=hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()
    if len(keep)!=22 or sha!=head_payload["train_pairs_sha256"]:
        raise ValueError("Historical training pair identity mismatch")
    return ([r for i in keep for r in pairs[i][:2]],
            [p for i in keep for p in pathpairs[i]],[h for i in keep for h in hashpairs[i]])


def run(a):
    if digest(a.head)!=HEAD_SHA:
        raise ValueError("Frozen head mismatch")
    payload=json.loads(a.head.read_text())
    rows=load(a.selection)
    tr,tp,th=training(a.matched_selection,a.matched_media,a.train_media,payload)
    if {r["location"] for r in tr}&{r["location"] for r in rows}:
        raise ValueError("Location leakage")
    hf=a.media/"hashes.json"; ev=json.loads(hf.read_text())
    rv=json.loads(a.review.read_text())
    if ev["selection_sha256"]!=PIN or rv["selection_sha256"]!=PIN or rv["hashes_sha256"]!=digest(hf) or rv.get("completed_before_predictions") is not True:
        raise ValueError("Unbound review")
    decisions=rv["photo_decisions"]
    evidence=ev["evidence"]
    prekeep=review_pairs(rows,evidence,decisions,set())
    avail=[i for i,e in enumerate(evidence) if "hashes" in e]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in avail]
    hashes=[inspect_image(p,rows[i]) for p,i in zip(paths,avail)]
    if hashes!=[evidence[i]["hashes"] for i in avail]:
        raise ValueError("Held-out bytes changed after review")
    # Screen train/val/test over all retrieved images, not only those retained.
    result=screen(tr+[rows[i] for i in avail],tp+paths,th+hashes)
    if not result["complete"]:
        raise ValueError("Incomplete cross-split duplicate screen")
    excluded={avail[j-len(tr)-1]+1 for pair in result["pairs"] for j in pair if j>len(tr)}
    keep=review_pairs(rows,evidence,decisions,excluded)
    if not keep:
        raise ValueError("No complete pairs after conservative exclusion")
    a.output.mkdir()
    # Private evidence is persisted before inference.
    sf=a.output/"private-screen.json"
    sf.write_text(json.dumps({"selection_sha256":PIN,"review_sha256":digest(a.review),
                              "screen":result,"excluded_ordinals":sorted(excluded)},sort_keys=True,indent=2)+"\n")
    head=load_presence(a.head)
    feature=encoder(a.backbone)
    scores={"val":[],"test":[]}; strata={s:{"matched":[],"mismatched":[]} for s in scores}
    started=time.perf_counter()
    labels={s:Counter() for s in scores}
    for i in keep:
        ps=[a.media/"photos"/f"{j+1:04d}.jpg" for j in (i,i+1)]
        pair=tuple(float(head.scores(feature(p))[0]) for p in ps)
        s=rows[i]["split"]
        scores[s].append(pair)
        labels[s][rows[i]["label"]]+=1
        strata[s]["matched" if low_chroma(ps[0])==low_chroma(ps[1]) else "mismatched"].append(pair)
    elapsed=time.perf_counter()-started
    summary={"selection_sha256":PIN,"head_sha256":HEAD_SHA,"review_sha256":digest(a.review),
             "screen_sha256":digest(sf),"reconstructed_training_pairs":len(tr)//2,
             "available_images":len(avail),"review_counts":dict(Counter(decisions)),
             "candidate_union":len(result["pairs"]),"screen_cross_pairs":result["cross_pairs"],
             "dhash_candidates":result["dhash_candidates"],"geometry_candidates":result["geometry_candidates"],
             "exact_cross_groups":result["exact_cross_groups"],"excluded_endpoints":len(excluded),
             "reviewed_complete_pairs":len(prekeep),"retained_complete_pairs":len(keep),
             "by_split":{s:metrics(v) for s,v in scores.items()},
             "animal_label_counts":{s:dict(v) for s,v in labels.items()},
             "low_chroma_strata":{s:{k:metrics(v) for k,v in vv.items()} for s,vv in strata.items()},
             "elapsed_seconds":elapsed,"automatic_identifications":0,"threshold":None}
    (a.output/"metrics.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("selection","media","review","matched-selection","matched-media","train-media","head","backbone","output"):
        p.add_argument("--"+field,type=Path,required=True)
    run(p.parse_args())
