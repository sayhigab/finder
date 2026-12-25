"""Fallback fit only from reviewed train images after full acquisition blocked.

No cross-split screen, no validation/test embeddings, scores or threshold.
"""
import argparse
from collections import Counter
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
from species_gate_media import SELECTED_SHA256,load_selection
from species_gate_train import group, retained, support
from species_pilot_media import inspect_image
from species_pilot_selection import digest


def run(selection,media,review_file,backbone,output):
    if output.exists():
        raise ValueError("Choose a fresh output")
    rows=load_selection(selection)
    indices=[i for i,r in enumerate(rows) if r["split"]=="train"]
    train_rows=[rows[i] for i in indices]
    paths=[media/"photos"/f"{i+1:04d}.jpg" for i in indices]
    review=json.loads(review_file.read_text())
    if (review.get("selection_sha256")!=SELECTED_SHA256
            or review.get("completed_before_predictions") is not True
            or review.get("train_ordinals")!=[i+1 for i in indices]
            or review.get("photo_hashes")!=[inspect_image(p,r) for p,r in zip(paths,train_rows)]):
        raise ValueError("Missing bound training-only media review")
    keep,_=retained(train_rows,review["photo_decisions"],review["photo_hashes"],[])
    actual_support=support(train_rows,keep)
    if not actual_support["train"]["passes"]:
        raise ValueError("Insufficient reviewed training support")
    start=time.perf_counter()
    encode=encoder(backbone)
    x=np.stack([encode(paths[i]) for i in keep])
    y=[group(train_rows[i]["label"]) for i in keep]
    with threadpool_limits(limits=4):
        scaler=StandardScaler().fit(x)
        model=LogisticRegression(C=1,max_iter=1000,random_state=42,class_weight="balanced").fit(scaler.transform(x),y)
        if tuple(model.classes_)!=GATE_LABELS or np.any(model.n_iter_>=1000):
            raise ValueError("Unexpected class order or nonconverged fit")
        subset_sha=hashlib.sha256(json.dumps([indices[i] for i in keep],separators=(",",":")).encode()).hexdigest()
        payload={"schema":GATE_SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                 "labels":list(GATE_LABELS),"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
                 "coef":model.coef_.tolist(),"intercept":model.intercept_.tolist(),"threshold":None,
                 "status":"experimental_always_abstain","selection_sha256":SELECTED_SHA256,
                 "review_sha256":digest(review_file),"train_indices_sha256":subset_sha}
        gate=SpeciesGate(payload)
        p=np.stack([gate.scores(v) for v in x])
        expected=model.predict_proba(scaler.transform(x))
        np.testing.assert_allclose(p,expected,atol=1e-6,rtol=1e-6)
    import torch
    import torchvision
    output.mkdir()
    file=output/"gate.json"
    file.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n")
    results={"status":"training_only_full_acquisition_blocked",
             "selection_sha256":SELECTED_SHA256,"review_sha256":digest(review_file),
             "train_indices_sha256":subset_sha,"gate_sha256":digest(file),"gate_bytes":file.stat().st_size,
             "training_images":len(keep),"training_support":actual_support["train"],
             "reviewed_training_images":len(indices),
             "review_decisions":dict(Counter(review["photo_decisions"])),
             "within_train_exact_duplicate_rows_excluded":sum(d.startswith("visible_") for d in review["photo_decisions"])-len(keep),
             "validation_images_used_for_fit":0,"test_images_used_for_fit":0,
             "validation_predictions":0,"test_predictions":0,"automatic_identifications":0,
             "threshold":None,"cross_split_screen_complete":False,
             "serialization_max_abs_error":float(np.max(np.abs(p-expected))),
             "feature_and_fit_seconds":time.perf_counter()-start,
             "runtime":{"numpy":np.__version__,"sklearn":sklearn.__version__,"torch":torch.__version__,"torchvision":torchvision.__version__}}
    (output/"metrics.json").write_text(json.dumps(results,sort_keys=True,indent=2)+"\n")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("selection","media","review","backbone","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(a.selection,a.media,a.review,a.backbone,a.output)
