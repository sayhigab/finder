"""Fixed models on locked events; no frame-label metric or bounding boxes."""
import argparse
import csv
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image, __version__ as pillow_version
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from evaluate_locked import raw_feature
from evaluate_swg import frozen_feature
from finder_audit.sequence_prediction import pool_event_probabilities,sequence_prediction_metrics
from finder_audit.provenance import stable_digest
from karoo_event_materialize import locked,local_path,SELECTION

LABEL_ORDER=("gemsbokoryx","kudu")
SPLITS=("train","seen_test","heldout_test")


def load_review(directory):
    preflight=json.loads((directory/"preflight.json").read_text())
    review=json.loads((directory/"review.json").read_text())
    if (preflight["selection_sha256"]!=SELECTION or preflight["events"]!=80 or preflight["frames"]!=240
        or preflight["cross_event_exact_duplicate_groups"]!=0 or review.get("preflight_sha256")!=hashlib.sha256((directory/"preflight.json").read_bytes()).hexdigest()
        or review.get("completed_before_predictions") is not True or review.get("frames_visually_screened")!=240
        or review.get("visible_people")!=0):
        raise ValueError("Pre-prediction visual screening or lock incomplete")
    pairs=json.loads((directory/"private-pairs.json").read_text())
    decisions=review.get("candidate_decisions")
    if not isinstance(decisions,list) or len(decisions)!=len(pairs) or len(pairs)!=preflight["review_count"] or any(x not in ("distinct","uncertain") for x in decisions):
        raise ValueError("Review incomplete or duplicate detected")
    return preflight,review


def verify_metrics(rows,report):
    labels=np.array([r[2] for r in rows])
    pred=np.array([int(np.argmax(r[3])) for r in rows])
    np.testing.assert_allclose(report["event_accuracy"],accuracy_score(labels,pred),rtol=0,atol=1e-12)
    np.testing.assert_allclose(report["macro_f1"],f1_score(labels,pred,labels=sorted(set(labels)),average="macro"),rtol=0,atol=1e-12)
    matrix=confusion_matrix(labels,pred,labels=[0,1])
    reconstructed=np.zeros((2,2),dtype=int)
    for cell in report["confusion_cells"]:reconstructed[cell["actual_index"],cell["predicted_index"]]=cell["events"]
    np.testing.assert_array_equal(matrix,reconstructed)
    by_group=defaultdict(list)
    for r,p in zip(rows,pred):by_group[r[0]].append(r[2]==p)
    np.testing.assert_allclose(report["equal_camera_event_accuracy"],np.mean([np.mean(v) for v in by_group.values()]),rtol=0,atol=1e-12)


def export_inputs(directory,events,model_name,frame_probabilities):
    """Explicit local-only export for reproducing the score CLI; never public."""
    output=directory/"private-score-inputs"/model_name
    output.mkdir(parents=True,exist_ok=False)
    def write(name,header,rows):
        with (output/name).open("x",encoding="utf-8",newline="") as f:
            w=csv.writer(f);w.writerow(header);w.writerows(rows)
    write("events.csv",("event_id","group","split","label"),
          [(e["event"],e["location"],"train" if e["split"]=="train" else "test",e["label"]) for e in events])
    write("frames.csv",("frame_id","event_id"),[(f["id"],e["event"]) for e in events for f in e["frames"]])
    write("scores.csv",("frame_id","probabilities"),[(f["id"],json.dumps(frame_probabilities[i,j].tolist(),allow_nan=False,separators=(",",":")))
          for i,e in enumerate(events) for j,f in enumerate(e["frames"])])
    (output/"classes.json").write_text(json.dumps({"schema_version":1,"labels":list(LABEL_ORDER)},indent=2)+"\n",encoding="utf-8")
    return output


def evaluate(directory,export_frame_scores=False):
    events=locked(directory)
    preflight,review=load_review(directory)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    if stable_digest(hashes)!=preflight["ordered_byte_hash_digest"]:raise ValueError("Byte fingerprints changed")
    for i in range(80):
        for j in range(3):
            if hashlib.sha256(local_path(directory,i,j).read_bytes()).hexdigest()!=hashes[i*3+j]:
                raise ValueError("Frame bytes changed after review")
    feature,model_meta=frozen_feature("resnet50_frozen",directory/"weights")
    models={"raw_pixels":(raw_feature,False), "resnet50_frozen":(feature,True)}
    results={}
    targets=np.array([e["label"] for e in events])
    training=np.array([e["split"]=="train" for e in events])
    for name,(extract,standardize) in models.items():
        features=[]
        for i in range(len(events)):
            frames=[]
            for j in range(3):
                with Image.open(local_path(directory,i,j)) as im:frames.append(extract(im.convert("RGB")))
            features.append(np.stack(frames))
            if (i+1)%20==0: print(name,"features",i+1,flush=True)
        features=np.asarray(features,dtype=np.float64)
        if not np.isfinite(features).all():raise ValueError("Nonfinite feature")
        pooled=features.mean(axis=1)
        estimator=LogisticRegression(C=1,max_iter=1000,random_state=42)
        model=make_pipeline(StandardScaler(),estimator) if standardize else estimator
        with threadpool_limits(limits=2):
            model.fit(pooled[training],targets[training])
        if estimator.n_iter_.max()>=1000 or tuple(model.classes_)!=LABEL_ORDER:raise ValueError("Fit failed or class order differs")
        primary=model.predict_proba(pooled)
        # Alternative pooling under the exact same trained event-level model.
        frame_probs=model.predict_proba(features.reshape(-1,features.shape[-1])).reshape(80,3,2)
        alternate=np.stack([pool_event_probabilities(["1","2","3"],{str(j+1):v for j,v in enumerate(frame_probs[i])},2) for i in range(80)])
        np.testing.assert_allclose(alternate,frame_probs.mean(axis=1),rtol=0,atol=1e-12)
        summary={}
        for s in SPLITS:
            ids=[i for i,e in enumerate(events) if e["split"]==s]
            def metric(probs):
                rows=[(events[i]["location"],events[i]["event"],LABEL_ORDER.index(events[i]["label"]),probs[i]) for i in ids]
                result=sequence_prediction_metrics(rows,2)
                verify_metrics(rows,result)
                return result
            summary[s]={"primary_mean_features":metric(primary),"alternative_mean_frame_probabilities":metric(alternate),
                        "event_predictions_differ":int(sum(primary[i].argmax()!=alternate[i].argmax() for i in ids))}
        if export_frame_scores:export_inputs(directory,events,name,frame_probs)
        results[name]=summary
    report={"schema_version":1,"scope":"whole_event_predictions_only","selection_sha256":SELECTION,
       "model":model_meta,"preflight":preflight,"review":{"frames_visually_screened":240,
         "candidate_decisions":dict(Counter(review["candidate_decisions"])),"unreviewed_candidates":preflight["candidate_count"]-preflight["review_count"]},
       "class_order":list(LABEL_ORDER),"versions":{"python":platform.python_version(),"numpy":np.__version__,
         "pillow":pillow_version,"sklearn":sklearn.__version__},"models":results,
       "reference_metrics_agree":True}
    path=directory/"results.json"
    with path.open("x",encoding="utf-8") as f:json.dump(report,f,indent=2);f.write("\n")
    print(json.dumps({m:{s:{k:v["event_accuracy"] for k,v in r.items() if isinstance(v,dict)} for s,r in summaries.items()} for m,summaries in results.items()},indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--export-frame-scores",action="store_true",help="Explicit private local score inputs; never share automatically")
    args=p.parse_args()
    evaluate(args.directory,args.export_frame_scores)
