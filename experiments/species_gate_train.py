"""Train the experimental WCS gate, with mandatory deployment abstention."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import sklearn
from scipy.stats import beta
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import BACKBONE_NAME, BACKBONE_SHA256, LABELS, load_head, encoder
from finder_audit.species_gate import GATE_SCHEMA, GATE_LABELS, SpeciesGate
from species_gate_selection import OTHER
from species_gate_media import SELECTED_SHA256, load_selection
from species_pilot_media import inspect_image
from species_pilot_selection import digest
from species_pilot_train import GRID


def group(label):
    return "empty" if label == "empty" else "known" if label in LABELS else "other"


def retained(rows, decisions, hashes, pairs):
    if not len(rows) == len(hashes) == len(decisions):
        raise ValueError("Incomplete review")
    allowed = {"unclear_or_obscured", "possible_label_mismatch",
               "multiple_animals", "person_or_privacy_concern"}
    visible = set()
    for i,(row,d) in enumerate(zip(rows,decisions)):
        expected = "visible_empty_no_person" if row["label"] == "empty" else "visible_annotated_animal_no_person"
        if d == expected:
            visible.add(i)
        elif d not in allowed:
            raise ValueError("Unresolved photo decision")
    train_dup = set()
    for key in ("file_sha256","pixel_sha256"):
        groups = defaultdict(list)
        for i,h in enumerate(hashes):
            if rows[i]["split"] == "train":
                groups[h[key]].append(i)
        train_dup.update(i for values in groups.values() if len(values)>1 for i in values)
    cross = set()
    for pair in pairs:
        if (len(pair)!=2 or not all(type(i) is int and 1<=i<=len(rows) for i in pair)
                or pair[0]>=pair[1] or rows[pair[0]-1]["split"]==rows[pair[1]-1]["split"]):
            raise ValueError("Invalid cross-split pair")
        cross.update(i-1 for i in pair)
    return sorted(visible-train_dup-cross), sorted(i for i in visible-train_dup if rows[i]["split"]=="train")


def support(rows, keep):
    c = Counter((rows[i]["split"],rows[i]["label"]) for i in keep)
    out = {}
    for split in ("train","val","test"):
        by_group = {}
        for g in GATE_LABELS:
            subset = [rows[i] for i in keep if rows[i]["split"] == split and group(rows[i]["label"]) == g]
            by_group[g] = {"n":len(subset),"locations":len({r["location"] for r in subset})}
        label_support = {label:c[split,label] for label in (*LABELS,*OTHER[split],"empty")}
        passed = (all(label_support[label]>=12 for label in (*LABELS,*OTHER[split]))
                  and label_support["empty"]>=24) if split=="train" else (
                   all(label_support[label]>=3 for label in LABELS)
                   and all(by_group[g]["n"]>=12 and by_group[g]["locations"]>=6 for g in GATE_LABELS))
        out[split]={"labels":label_support,"groups":by_group,"passes":passed}
    return out


def outcomes(rows, old_p, gate_p, pair):
    known = np.array([r["label"] in LABELS for r in rows])
    empty = np.array([r["label"] == "empty" for r in rows])
    pred = np.argmax(old_p,axis=1)
    correct = np.array([LABELS[i]==r["label"] for i,r in zip(pred,rows)])
    ranking = np.argsort(-old_p,axis=1,kind="stable")
    if pair is None:
        accepted = np.zeros(len(rows),bool)
    else:
        pt,gt=pair
        accepted=(old_p.max(axis=1)>=pt)&(gate_p[:,GATE_LABELS.index("known")]>=gt)
    u=~known & ~empty
    counts = {"known": {"n":int(known.sum()),"top1":int((known&correct).sum()),
                        "top3":sum(r["label"] in tuple(LABELS[i] for i in rank[:3]) for r,rank in zip(rows,ranking) if r["label"] in LABELS),
                        "accepted":int((known&accepted).sum()),"accepted_correct":int((known&accepted&correct).sum())}}
    for g,mask in (("other",u),("empty",empty)):
        n=int(mask.sum()); x=int((accepted&mask).sum())
        counts[g]={"n":n,"false_accepted":x,"one_sided_95_upper_iid_events":float(beta.ppf(.95,x+1,n-x)) if n and x<n else 1.0 if n else None}
    for g,mask in (("known",known),("other",u),("empty",empty)):
        counts[g]["locations"]=len({row["location"] for row,k in zip(rows,mask) if k})
    counts["gate_group_confusion"] = {
        g:dict(Counter(GATE_LABELS[int(i)] for r,i in zip(rows,gate_p.argmax(axis=1)) if group(r["label"])==g))
        for g in GATE_LABELS}
    return counts


def select_pair(rows,old_p,gate_p,baseline=False):
    if not all(any(group(r["label"])==g for r in rows) for g in GATE_LABELS):
        raise ValueError("Missing validation group")
    trials=[]
    for pt in GRID:
        for gt in ((0.0,) if baseline else GRID):
            r=outcomes(rows,old_p,gate_p,(pt,gt))
            k,u,e=r["known"],r["other"],r["empty"]
            passes=(k["accepted"]>0 and 10*k["accepted_correct"]>=9*k["accepted"]
                    and 10*u["false_accepted"]<=u["n"] and 10*e["false_accepted"]<=e["n"])
            trials.append({"rank_threshold":pt,"gate_threshold":gt,"known_accepted":k["accepted"],
                           "known_correct":k["accepted_correct"],"unknown_accepted":u["false_accepted"],
                           "empty_accepted":e["false_accepted"],"passes":passes})
    passing=[t for t in trials if t["passes"]]
    best=max(passing,key=lambda t:(t["known_correct"],t["rank_threshold"],t["gate_threshold"])) if passing else None
    return ((best["rank_threshold"],best["gate_threshold"]) if best else None),trials


def run(selection,media,review_file,backbone,old_head,output):
    if output.exists():
        raise ValueError("Choose a fresh output")
    rows=load_selection(selection)
    hp=media/"private-hashes.json"; sp=media/"private-screen.json"
    hashes=json.loads(hp.read_text())
    screen=json.loads(sp.read_text())
    review=json.loads(review_file.read_text())
    if (hashes["selection_sha256"]!=SELECTED_SHA256 or screen["selection_sha256"]!=SELECTED_SHA256
            or screen["hashes_sha256"]!=digest(hp) or screen["complete"] is not True
            or review.get("selection_sha256")!=SELECTED_SHA256
            or review.get("hashes_sha256")!=digest(hp)
            or review.get("completed_before_predictions") is not True):
        raise ValueError("Unbound media/review/screen")
    paths=[media/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    if [inspect_image(p,r) for p,r in zip(paths,rows)]!=hashes["hashes"]:
        raise ValueError("Media changed after review")
    keep,fallback=retained(rows,review["photo_decisions"],hashes["hashes"],screen["pairs"])
    full_support=support(rows,keep)
    use_full=all(full_support[s]["passes"] for s in ("train","val","test"))
    selected=keep if use_full else fallback
    actual_support=support(rows,selected)
    if not actual_support["train"]["passes"]:
        raise ValueError("Insufficient training-only support; no fitting")
    old=load_head(old_head)
    encode=encoder(backbone)
    start=time.perf_counter()
    train=[i for i in selected if rows[i]["split"]=="train"]
    x=np.stack([encode(paths[i]) for i in train])
    y=[group(rows[i]["label"]) for i in train]
    with threadpool_limits(limits=4):
        scaler=StandardScaler().fit(x)
        model=LogisticRegression(C=1,max_iter=1000,random_state=42,class_weight="balanced").fit(scaler.transform(x),y)
        if tuple(model.classes_)!=GATE_LABELS or np.any(model.n_iter_>=1000):
            raise ValueError("Unexpected class order or nonconverged fit")
        payload={"schema":GATE_SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                 "labels":list(GATE_LABELS),"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
                 "coef":model.coef_.tolist(),"intercept":model.intercept_.tolist(),"threshold":None,
                 "status":"experimental_always_abstain","selection_sha256":SELECTED_SHA256,
                 "review_sha256":digest(review_file),"screen_sha256":digest(sp),
                 "train_indices_sha256":hashlib.sha256(json.dumps(train,separators=(",",":")).encode()).hexdigest()}
        gate=SpeciesGate(payload)
        g=np.stack([gate.scores(v) for v in x])
        p=model.predict_proba(scaler.transform(x))
        np.testing.assert_allclose(g,p,atol=1e-6,rtol=1e-6)
        results={"status":"internal_development_only" if use_full else "training_only_support_gate_blocked",
                 "selection_sha256":SELECTED_SHA256,"screen_sha256":digest(sp),
                 "review_sha256":digest(review_file),"review_decisions":dict(Counter(review["photo_decisions"])),
                 "full_screen_support":full_support,"actual_support":actual_support,
                 "serialization_max_abs_error":float(np.max(np.abs(g-p))),
                 "train_indices_sha256":payload["train_indices_sha256"],
                 "old_head_sha256":digest(old_head),"automatic_identifications":0,
                 "training_images":len(train),"validation_predictions":0,"test_predictions":0}
        if use_full:
            val=[i for i in selected if rows[i]["split"]=="val"]
            v=np.stack([encode(paths[i]) for i in val]); rv=[rows[i] for i in val]
            op=np.stack([old.scores(f) for f in v]); gp=np.stack([gate.scores(f) for f in v])
            pair,trials=select_pair(rv,op,gp); base,base_trials=select_pair(rv,op,gp,baseline=True)
            results.update(validation_predictions=len(val),validation_joint_trials=trials,
                           validation_rank_only_trials=base_trials,diagnostic_joint_threshold=pair,
                           diagnostic_rank_only_threshold=base)
            # The thresholds are now frozen; no test inputs or outcomes were used.
            test=[i for i in selected if rows[i]["split"]=="test"]
            v=np.stack([encode(paths[i]) for i in test]); rt=[rows[i] for i in test]
            ot=np.stack([old.scores(f) for f in v]); gt=np.stack([gate.scores(f) for f in v])
            results.update(test_predictions=len(test),test_joint=outcomes(rt,ot,gt,pair),
                           test_rank_only=outcomes(rt,ot,gt,base))
    results["feature_and_fit_seconds"]=time.perf_counter()-start
    import torch
    import torchvision
    results["runtime"]={"numpy":np.__version__,"sklearn":sklearn.__version__,
                        "torch":torch.__version__,"torchvision":torchvision.__version__}
    output.mkdir()
    file=output/"gate.json"
    file.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n")
    results["gate_sha256"]=digest(file); results["gate_bytes"]=file.stat().st_size
    (output/"metrics.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in results.items() if not k.endswith("trials")},indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("selection","media","review","backbone","old-head","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(a.selection,a.media,a.review,a.backbone,a.old_head,a.output)
