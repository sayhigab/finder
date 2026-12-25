"""Camera-matched train-only correction. Never output species identification."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import BACKBONE_NAME,BACKBONE_SHA256,encoder
from finder_audit.species_gate import GATE_SCHEMA,GATE_LABELS,SpeciesGate
from species_gate_selection import KNOWN
from species_gate_train import group,retained,support
from species_gate_media import load_selection,contact,fetch_with_mirror
from species_pilot_media import inspect_image
from species_pilot_selection import eligible_rows,digest

SEED="finder-species-gate-matched-v1"


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED,*fields],separators=(",",":"),ensure_ascii=True).encode()).hexdigest()


def choose_blanks(candidates,animals,prior,limits=(36,24)):
    strata=defaultdict(set)
    for r in animals:
        strata[r["location"]].add(group(r["label"]))
    excluded={field:{r[field] for r in prior} for field in ("sequence","image_id","path")}
    events={}
    for r in candidates:
        if (r["split"]!="train" or r["label"]!="empty" or r["bbox"] is not None
                or any(r[field] in values for field,values in excluded.items())
                or len(strata.get(r["location"],set()))!=1):
            continue
        seq=r["sequence"]
        if seq not in events or rank("frame",r["image_id"])<rank("frame",events[seq]["image_id"]):
            events[seq]=r
    selected=[]
    for s,quota in zip(("known","other"),limits):
        seen=set()
        for r in sorted(events.values(),key=lambda r:rank("event",r["sequence"])):
            if strata[r["location"]]=={s} and r["location"] not in seen:
                selected.append(dict(r,matched_group=s))
                seen.add(r["location"])
            if len(seen)==quota:
                break
    return selected


def select(metadata,prior_selection,prior_review,output):
    rows=load_selection(prior_selection)
    review=json.loads(prior_review.read_text())
    indices=[i for i,r in enumerate(rows) if r["split"]=="train"]
    if review["train_ordinals"]!=[i+1 for i in indices] or review.get("completed_before_predictions") is not True:
        raise ValueError("Invalid prior train review")
    trains=[rows[i] for i in indices]
    keep,_=retained(trains,review["photo_decisions"],review["photo_hashes"],[])
    retained_animals=[dict(trains[i],prior_ordinal=indices[i]+1,prior_hash=review["photo_hashes"][i])
                      for i in keep if trains[i]["label"]!="empty"]
    eligible,_,_=eligible_rows(metadata,set(),include_train_empty=True)
    blanks=choose_blanks(eligible.get(("train","empty"),[]),retained_animals,rows)
    output.mkdir()
    file=output/"selection.json"
    payload={"seed":SEED,"prior_review_sha256":digest(prior_review),
             "animals":retained_animals,"blanks":blanks}
    file.write_text(json.dumps(payload,sort_keys=True,indent=2)+"\n")
    result={"selection_sha256":digest(file),"prior_review_sha256":digest(prior_review),
            "animal_count":len(retained_animals),"selected_blanks":len(blanks),
            "matched_group_counts":dict(Counter(r["matched_group"] for r in blanks))}
    (output/"summary.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))


def load_manifest(selection,pin):
    if digest(selection)!=pin:
        raise ValueError("Matched cohort SHA-256 mismatch")
    return json.loads(selection.read_text())


def materialize(selection,pin,output):
    data=load_manifest(selection,pin)
    output.mkdir()
    (output/"photos").mkdir()
    rows=data["blanks"]
    paths=[output/"photos"/f"{i+1:04d}.jpg" for i in range(len(rows))]
    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes=list(pool.map(fetch_with_mirror,[(i,r,p) for i,(r,p) in enumerate(zip(rows,paths),1)]))
    (output/"hashes.json").write_text(json.dumps({"selection_sha256":pin,
                         "photo_hashes":[h for h,s in hashes],"sources":[s for h,s in hashes]},sort_keys=True,indent=2)+"\n")
    contact(rows,paths,output/"contact")


def run(selection,pin,media,old_media,review_file,backbone,output):
    data=load_manifest(selection,pin)
    animal_rows,blank_rows=data["animals"],data["blanks"]
    review=json.loads(review_file.read_text())
    hashes_doc=json.loads((media/"hashes.json").read_text())
    if (review["selection_sha256"]!=pin or hashes_doc["selection_sha256"]!=pin
            or review["hashes_sha256"]!=digest(media/"hashes.json")
            or review.get("completed_before_predictions") is not True):
        raise ValueError("Missing pre-prediction review")
    paths=[old_media/"photos"/f'{r["prior_ordinal"]:04d}.jpg' for r in animal_rows]+[
           media/"photos"/f"{i+1:04d}.jpg" for i in range(len(blank_rows))]
    rows=animal_rows+blank_rows
    hashes=[r["prior_hash"] for r in animal_rows]+hashes_doc["photo_hashes"]
    if [inspect_image(p,r) for p,r in zip(paths,rows)]!=hashes:
        raise ValueError("Media changed after review")
    decisions=["visible_annotated_animal_no_person"]*len(animal_rows)+review["photo_decisions"]
    keep,_=retained(rows,decisions,hashes,[])
    actual_support=support(rows,keep)["train"]
    matched=Counter(rows[i]["matched_group"] for i in keep if rows[i]["label"]=="empty")
    if not actual_support["passes"] or any(matched[g]<12 for g in ("known","other")):
        raise ValueError("Insufficient matched blank training support")
    if len({rows[i]["location"] for i in keep if rows[i]["label"]=="empty"})!=sum(matched.values()):
        raise ValueError("Duplicate blank location")
    loc=defaultdict(set)
    for i in keep:loc[group(rows[i]["label"])].add(rows[i]["location"])
    if not loc["empty"]<=loc["known"]|loc["other"]:
        raise ValueError("Retained blank lost its matching animal")
    start=time.perf_counter()
    feature=encoder(backbone)
    x=np.stack([feature(paths[i]) for i in keep]); y=[group(rows[i]["label"]) for i in keep]
    with threadpool_limits(limits=4):
        scaler=StandardScaler().fit(x)
        m=LogisticRegression(C=1,max_iter=1000,class_weight="balanced",random_state=42).fit(scaler.transform(x),y)
        if tuple(m.classes_)!=GATE_LABELS or np.any(m.n_iter_>=1000):
            raise ValueError("Class order or convergence failure")
        payload={"schema":GATE_SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                 "labels":list(GATE_LABELS),"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
                 "coef":m.coef_.tolist(),"intercept":m.intercept_.tolist(),"threshold":None,
                 "status":"experimental_always_abstain","selection_sha256":pin,
                 "prior_review_sha256":data["prior_review_sha256"],"review_sha256":digest(review_file),
                 "train_indices_sha256":hashlib.sha256(json.dumps(keep,separators=(",",":")).encode()).hexdigest()}
        gate=SpeciesGate(payload)
        actual=np.stack([gate.scores(v) for v in x]); ref=m.predict_proba(scaler.transform(x))
        np.testing.assert_allclose(actual,ref,atol=1e-6,rtol=1e-6)
    output.mkdir()
    file=output/"gate.json"
    file.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n")
    result={"status":"matched_location_training_only","selection_sha256":pin,
            "gate_sha256":digest(file),"gate_bytes":file.stat().st_size,"training_images":len(keep),
            "training_support":actual_support,"matched_blanks":dict(matched),
            "locations_empty_and_known":len(loc["empty"]&loc["known"]),
            "locations_empty_and_other":len(loc["empty"]&loc["other"]),
            "reviewed_blank_count":len(blank_rows),"blank_review_decisions":dict(Counter(review["photo_decisions"])),
            "review_sha256":digest(review_file),"prior_review_sha256":data["prior_review_sha256"],
            "train_indices_sha256":payload["train_indices_sha256"],"threshold":None,
            "validation_predictions":0,"test_predictions":0,"automatic_identifications":0,
            "serialization_max_abs_error":float(np.max(np.abs(actual-ref))),
            "feature_and_fit_seconds":time.perf_counter()-start}
    (output/"metrics.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="step",required=True)
    for step,opts in (("select",("metadata","prior-selection","prior-review","output")),
                      ("media",("selection","output")),
                      ("fit",("selection","media","old-media","review","backbone","output"))):
        s=sub.add_parser(step)
        for opt in opts:s.add_argument("--"+opt,required=True,type=Path)
        if step!="select":s.add_argument("--pin",required=True)
    a=p.parse_args()
    if a.step=="select":select(a.metadata,a.prior_selection,a.prior_review,a.output)
    elif a.step=="media":materialize(a.selection,a.pin,a.output)
    else:run(a.selection,a.pin,a.media,a.old_media,a.review,a.backbone,a.output)
