"""Fit a matched-camera binary presence-only head from reviewed training pairs."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import BACKBONE_NAME,BACKBONE_SHA256,FEATURES,encoder
from finder_audit.species_gate import PRESENCE_SCHEMA,PRESENCE_LABELS,PresenceHead
from species_gate_matched import load_manifest,rank
from species_gate_train import group
from species_pilot_media import inspect_image
from species_pilot_selection import digest


def pair_rows(animals,blanks,decisions):
    if len(blanks)!=len(decisions) or len({r["location"] for r in blanks})!=len(blanks):
        raise ValueError("Incomplete reviews or repeated blank camera")
    groups=defaultdict(list)
    for r in animals:
        if r["split"]!="train" or r["label"]=="empty":
            raise ValueError("Invalid animal training row")
        groups[r["location"]].append(r)
    pairs=[]
    allowed={"unclear_or_obscured","person_or_privacy_concern","possible_label_mismatch","multiple_animals","unavailable"}
    for i,(blank,decision) in enumerate(zip(blanks,decisions)):
        if blank["split"]!="train" or blank["label"]!="empty" or blank["bbox"] is not None:
            raise ValueError("Invalid blank training row")
        if decision=="visible_empty_no_person":
            if not groups[blank["location"]]:
                raise ValueError("No matching reviewed animal")
            animal=min(groups[blank["location"]],key=lambda r:rank("paired-animal",r["image_id"]))
            if animal["sequence"]==blank["sequence"]:
                raise ValueError("Animal and blank share event")
            pairs.append((animal,blank,i))
        elif decision not in allowed:
            raise ValueError("Unresolved blank review")
    return pairs


def without_duplicates(pairs,hashes):
    if len(pairs)!=len(hashes):
        raise ValueError("Missing pair hashes")
    excluded=set()
    for field in ("file_sha256","pixel_sha256"):
        groups=defaultdict(list)
        for i,(a,b) in enumerate(hashes):
            groups[a[field]].append(i)
            groups[b[field]].append(i)
        excluded.update(i for idx in groups.values() if len(idx)>1 for i in idx)
    return [i for i in range(len(pairs)) if i not in excluded]


def run(selection,pin,media,old_media,review_file,backbone,output):
    data=load_manifest(selection,pin)
    review=json.loads(review_file.read_text())
    hashes_doc=json.loads((media/"hashes.json").read_text())
    if (review["selection_sha256"]!=pin or hashes_doc["selection_sha256"]!=pin
            or review["hashes_sha256"]!=digest(media/"hashes.json")
            or review.get("completed_before_predictions") is not True):
        raise ValueError("Unbound blank review")
    pairs=pair_rows(data["animals"],data["blanks"],review["photo_decisions"])
    paths=[]; hashes=[]
    for a,b,i in pairs:
        ap=old_media/"photos"/f'{a["prior_ordinal"]:04d}.jpg'
        bp=media/"photos"/f"{i+1:04d}.jpg"
        h=(inspect_image(ap,a),inspect_image(bp,b))
        if h!=(a["prior_hash"],hashes_doc["photo_hashes"][i]):
            raise ValueError("Media changed")
        paths.append((ap,bp));hashes.append(h)
    keep=without_duplicates(pairs,hashes)
    if len(keep)<18:
        raise ValueError("Too few unique complete camera pairs")
    start=time.perf_counter()
    feature=encoder(backbone)
    x=np.stack([feature(p) for i in keep for p in paths[i]])
    y=list(PRESENCE_LABELS)*len(keep)
    with threadpool_limits(limits=4):
        scaler=StandardScaler().fit(x)
        m=LogisticRegression(C=1,max_iter=1000,random_state=42).fit(scaler.transform(x),y)
        if tuple(m.classes_)!=PRESENCE_LABELS or m.coef_.shape!=(1,FEATURES) or np.any(m.n_iter_>=1000):
            raise ValueError("Unexpected binary fit")
        payload={"schema":PRESENCE_SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                 "labels":list(PRESENCE_LABELS),"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
                 "coef":[[0.0]*FEATURES,m.coef_[0].tolist()],"intercept":[0.0,float(m.intercept_[0])],
                 "threshold":None,"status":"experimental_always_abstain","selection_sha256":pin,
                 "prior_review_sha256":data["prior_review_sha256"],"review_sha256":digest(review_file),
                 "train_pairs_sha256":hashlib.sha256(json.dumps([(pairs[i][0]["prior_ordinal"],pairs[i][2]+1)
                                                    for i in keep],separators=(",",":")).encode()).hexdigest()}
        head=PresenceHead(payload)
        actual=np.stack([head.scores(v) for v in x])
        ref=m.predict_proba(scaler.transform(x))
        np.testing.assert_allclose(actual,ref,atol=1e-6,rtol=1e-6)
    output.mkdir()
    file=output/"presence.json"
    file.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n")
    result={"status":"matched_binary_presence_training_only","selection_sha256":pin,
            "presence_sha256":digest(file),"presence_bytes":file.stat().st_size,"train_pairs":len(keep),
            "training_images":2*len(keep),"class_support":{"animal":len(keep),"empty":len(keep)},
            "camera_locations":len(keep),"animal_label_support":dict(Counter(pairs[i][0]["label"] for i in keep)),
            "matched_animal_groups":dict(Counter(group(pairs[i][0]["label"]) for i in keep)),
            "reviewed_blanks":len(data["blanks"]),"blank_review_decisions":dict(Counter(review["photo_decisions"])),
            "pairs_excluded_for_exact_duplicates":len(pairs)-len(keep),"review_sha256":digest(review_file),
            "prior_review_sha256":data["prior_review_sha256"],"train_pairs_sha256":payload["train_pairs_sha256"],
            "threshold":None,"validation_predictions":0,"test_predictions":0,"automatic_identifications":0,
            "serialization_max_abs_error":float(np.max(np.abs(actual-ref))),
            "feature_and_fit_seconds":time.perf_counter()-start}
    (output/"metrics.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("selection","media","old-media","review","backbone","output"):
        p.add_argument("--"+opt,required=True,type=Path)
    p.add_argument("--pin",required=True)
    a=p.parse_args()
    run(a.selection,a.pin,a.media,a.old_media,a.review,a.backbone,a.output)
