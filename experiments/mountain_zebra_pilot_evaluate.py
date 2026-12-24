"""Evaluate the locked near/far arms on an unchanged future test cohort."""
import argparse
from collections import Counter
import csv
import hashlib
from io import BytesIO
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image, __version__ as pillow_version
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from evaluate_locked import raw_feature
from evaluate_swg import frozen_feature
from finder_audit.paired_event_accuracy import paired_event_accuracy
from finder_audit.provenance import stable_digest
from mountain_zebra_pilot_media import SELECTION, locked, path
from mountain_zebra_pilot_review import gate

HERE=Path(__file__).resolve().parent


def pinned_review(directory):
    """Reuse the earlier completed review only for an identical preflight.

    The prior documented visual review contains uniform decisions. The
    identity-bound digest must reproduce; otherwise no decision is restored.
    This does not make any new visual judgement or generalize to new media.
    """
    raw=(directory/"preflight.json").read_bytes()
    if raw!=(HERE/"MOUNTAIN_ZEBRA_PILOT_PREFLIGHT.json").read_bytes():
        raise ValueError("Reacquired full media preflight differs from reviewed snapshot")
    preflight=json.loads(raw)
    prior=json.loads((HERE/"MOUNTAIN_ZEBRA_PILOT_REVIEW.json").read_text())
    pairs=json.loads((directory/"private-pairs.json").read_text())
    if (prior["event_screening"]!={"no_recognizable_person":preflight["events"]}
            or prior["candidate_review"]!={"distinct_visible_content":len(pairs)}
            or prior["candidate_digest"]!=stable_digest(pairs)):
        raise ValueError("Prior complete review does not cover the exact candidate set")
    review={"preflight_sha256":hashlib.sha256(raw).hexdigest(),"candidate_digest":stable_digest(pairs),
            "event_decisions":["no_recognizable_person"]*preflight["events"],
            "candidate_decisions":["distinct_visible_content"]*len(pairs)}
    if stable_digest(review)!=prior["review_sha256"]:
        raise ValueError("Prior review fingerprint differs")
    review_path=directory/"review.json"
    if not review_path.exists():
        with review_path.open("x",encoding="utf-8") as f:
            json.dump(review,f,indent=2);f.write("\n")
    result=gate(directory)
    if result!=prior:
        raise ValueError("Previously verified review changed")
    return preflight,result


def masks(events):
    if (len({e["event"] for e in events})!=len(events)
            or any(e["role"] not in ("shared","near_only","far_only","test") for e in events)):
        raise ValueError("Invalid event roles or repeated event")
    first=np.array([e["role"] in ("shared","far_only") for e in events])
    second=np.array([e["role"] in ("shared","near_only") for e in events])
    test=np.array([e["role"]=="test" for e in events])
    strata=Counter(e["stratum"] for e in events if e["role"] in ("shared","far_only"))
    if strata!=Counter(e["stratum"] for e in events if e["role"] in ("shared","near_only")):
        raise ValueError("Matched training strata differ")
    if (np.any(test&(first|second)) or int(first.sum())!=80 or int(second.sum())!=80
            or int((first&second).sum())!=75 or int(test.sum())!=178
            or strata!=Counter({1:20,2:20,3:20,4:20})):
        raise ValueError("Locked training/test support differs")
    return first,second,test


def export_paired_input(directory,rows):
    """Explicit local-only exact test IDs and predictions; never publish."""
    directory.mkdir(parents=True,exist_ok=False)
    for name,header,indices in (
        ("metadata.csv",("event_id","stratum","label"),(0,1,2)),
        ("first.csv",("event_id","prediction"),(0,3)),
        ("second.csv",("event_id","prediction"),(0,4)),
    ):
        with (directory/name).open("x",encoding="utf-8",newline="") as f:
            w=csv.writer(f);w.writerow(header)
            w.writerows(tuple(r[i] for i in indices) for r in rows)


def fit_compare(features,events,export_directory=None):
    first,second,test=masks(events)
    targets=np.array([int(e["label_ordinal"]) for e in events])
    if features.ndim!=2 or features.shape[0]!=len(events) or not np.isfinite(features).all():
        raise ValueError("Invalid feature matrix")
    predictions=[];fits=[]
    for mask in (first,second):
        estimator=LogisticRegression(C=1,max_iter=2000,random_state=42)
        model=make_pipeline(StandardScaler(),estimator)
        with threadpool_limits(limits=2):
            model.fit(features[mask],targets[mask])
            train_prediction=model.predict(features[mask])
            prediction=model.predict(features[test])
        if tuple(model.classes_)!=(1,2) or estimator.n_iter_.max()>=2000:
            raise ValueError("Fit did not converge or class order differs")
        fits.append({"train_events":int(mask.sum()),"train_correct":int((train_prediction==targets[mask]).sum()),
                     "iterations":int(estimator.n_iter_.max())})
        predictions.append(prediction)
    ids=np.flatnonzero(test)
    rows=[(events[i]["event"],str(events[i]["stratum"]),str(targets[i]),str(a),str(b))
          for i,a,b in zip(ids,*predictions)]
    report=paired_event_accuracy(rows)
    # Independent sklearn and NumPy check with exact same test IDs.
    for key,pred in zip(("first","second"),predictions):
        y=targets[test]
        np.testing.assert_allclose(report[key+"_accuracy"],accuracy_score(y,pred),rtol=0,atol=1e-12)
        strata=np.array([events[i]["stratum"] for i in ids])
        macro=np.mean([accuracy_score(y[strata==s],pred[strata==s]) for s in sorted(set(strata))])
        np.testing.assert_allclose(report[key+"_macro_stratum_accuracy"],macro,rtol=0,atol=1e-12)
    a,b=(p==targets[test] for p in predictions)
    assert report["both_correct"]==int((a&b).sum())
    assert report["first_only_correct"]==int((a&~b).sum())
    assert report["second_only_correct"]==int((~a&b).sum())
    assert report["both_incorrect"]==int((~a&~b).sum())
    if export_directory is not None:
        export_paired_input(export_directory,rows)
        from finder_audit.paired_event_predictions import audit_paired_event_predictions
        independently_joined=audit_paired_event_predictions(export_directory/"metadata.csv",
            export_directory/"first.csv",export_directory/"second.csv")
        if independently_joined["paired_test"]!=report:
            raise AssertionError("Exported prediction audit differs")
    return {"far_fit":fits[0],"near_fit":fits[1],"paired_test":report}


def evaluate(directory,export_paired_inputs=False):
    events=locked(directory)
    preflight,review=pinned_review(directory)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    feature,metadata=frozen_feature("resnet50_frozen",directory/"weights")
    output={}
    # Independent frozen extraction once per representation; same matrix
    # used by both arm fits, no learning on any test event.
    for name,extract in (("raw_rgb_48",raw_feature),("resnet50_frozen",feature)):
        pooled=[];index=0
        for i,e in enumerate(events):
            values=[]
            for j,_ in enumerate(e["frames"]):
                raw=path(directory,i,j).read_bytes()
                if hashlib.sha256(raw).hexdigest()!=hashes[index]:
                    raise ValueError("Frame changed during feature extraction")
                index+=1
                with Image.open(BytesIO(raw)) as im:
                    values.append(extract(im.convert("RGB")))
            pooled.append(np.stack(values).astype(np.float64).mean(axis=0))
            if (i+1)%30==0:
                print(name,"features",i+1,flush=True)
        matrix=np.stack(pooled)
        if matrix.shape!=(263,6912 if name=="raw_rgb_48" else 2048):
            raise ValueError("Unexpected fixed feature dimension")
        output[name]=fit_compare(matrix,events,directory/"private-paired-inputs"/name if export_paired_inputs else None)
        output[name]["feature_dimension"]=matrix.shape[1]
        output[name]["feature_digest_sha256"]=hashlib.sha256(matrix.astype("<f8",copy=False).tobytes()).hexdigest()
    result={"protocol":"MOUNTAIN_ZEBRA_PILOT_PROTOCOL.md","selection_sha256":SELECTION,
            "preflight_sha256":hashlib.sha256((directory/"preflight.json").read_bytes()).hexdigest(),
            "review_sha256":review["review_sha256"],"review_reused_only_for_identical_media":True,
            "arms":{"first":"far_only","second":"near_exposed","training_each":80,
                    "shared_training":75,"changed_training":5,"fixed_test":178},
            "model":metadata,"versions":{"python":platform.python_version(),"numpy":np.__version__,
                     "pillow":pillow_version,"sklearn":sklearn.__version__},
            "results":output,"reference_metrics_agree":True}
    with (directory/"model-results.json").open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--export-paired-inputs",action="store_true",help="Explicit local-only fixed test labels and predictions; never publish")
    a=p.parse_args();evaluate(a.directory,a.export_paired_inputs)
