"""Fit numeric localization and paired full/crop heads from the locked training review.

Outputs are training-only. No validation or test images are read by this script.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import (
    BACKBONE_NAME, BACKBONE_SHA256, FEATURES, LABELS, SCHEMA, SpeciesHead,
    load_backbone, open_rgb, pooled_encoder,
)
from finder_audit.species_localization import (
    SCHEMA as SPATIAL_SCHEMA, GRID, SpatialHead, center_target, normalized_box,
    pixel_crop, spatial_encoder, iou, predict,
)
from species_gate_media import SELECTED_SHA256, load_selection
from species_gate_train import retained
from species_pilot_media import inspect_image
from species_pilot_selection import digest

REVIEW_SHA = "83e611b9cc17fd8b04fcb59bed311e57195cd6123f1e20fad80d7abd52660940"


def hash_indices(indices):
    return hashlib.sha256(json.dumps(indices,separators=(",",":")).encode()).hexdigest()


def load_training(selection,media,review_file):
    rows=[r for r in load_selection(selection) if r["split"]=="train"]
    if len(rows)!=236 or digest(review_file)!=REVIEW_SHA:
        raise ValueError("Wrong locked review")
    r=json.loads(review_file.read_text())
    paths=[media/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    if (r["selection_sha256"]!=SELECTED_SHA256 or not r["completed_before_predictions"]
            or r["train_ordinals"]!=list(range(1,len(rows)+1))
            or r["photo_hashes"]!=[inspect_image(p,row) for p,row in zip(paths,rows)]):
        raise ValueError("Review or media changed")
    keep,_=retained(rows,r["photo_decisions"],r["photo_hashes"],[])
    keep=[i for i in keep if r["photo_decisions"][i]=="visible_annotated_animal_no_person"]
    known=[i for i in keep if rows[i]["label"] in LABELS]
    support=Counter(rows[i]["label"] for i in known)
    if min(support.get(label,0) for label in LABELS)<10:
        raise ValueError("Insufficient six-class training data")
    return rows,paths,keep,known


def shared_fields(schema,indices):
    return {"schema":schema,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
            "threshold":None,"status":"unvalidated_training_only","selection_sha256":SELECTED_SHA256,
            "review_sha256":REVIEW_SHA,"train_subset_sha256":hash_indices(indices)}


def fit_rank(x,labels,indices):
    x=np.asarray(x,dtype=np.float64)
    scaler=StandardScaler().fit(x)
    z=scaler.transform(x)
    lr=LogisticRegression(C=1,max_iter=1000,random_state=42,class_weight="balanced").fit(z,labels)
    if tuple(lr.classes_)!=LABELS or np.any(lr.n_iter_>=1000):
        raise ValueError("Unexpected ranking class order or no convergence")
    payload={**shared_fields(SCHEMA,indices),"labels":list(LABELS),
             "mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
             "coef":lr.coef_.tolist(),"intercept":lr.intercept_.tolist()}
    head=SpeciesHead(payload)
    p=np.stack([head.scores(v) for v in x])
    expected=lr.predict_proba(z)
    np.testing.assert_allclose(p,expected,atol=1e-8,rtol=1e-8)
    return payload,head,float(np.max(np.abs(p-expected)))


def fit_spatial(grids,boxes,indices):
    grids=np.asarray(grids,dtype=np.float64)
    targets=[center_target(box) for box in boxes]
    cells=np.array([c for c,_ in targets])
    flat=grids.reshape(-1,FEATURES)
    y=np.zeros((len(grids),GRID*GRID),int)
    y[np.arange(len(grids)),cells]=1
    scaler=StandardScaler().fit(flat)
    z=scaler.transform(flat)
    lr=LogisticRegression(C=1,class_weight="balanced",random_state=42,max_iter=1000).fit(z,y.ravel())
    if np.any(lr.n_iter_>=1000) or list(lr.classes_)!=[0,1]:
        raise ValueError("Unexpected spatial class order or no convergence")
    positives=grids[np.arange(len(grids)),cells]
    boxscale=StandardScaler().fit(positives)
    ridge=Ridge(alpha=1).fit(boxscale.transform(positives),np.stack([t for _,t in targets]))
    payload={**shared_fields(SPATIAL_SCHEMA,indices),"grid":GRID,
             "mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
             "coef":lr.coef_[0].tolist(),"intercept":float(lr.intercept_[0]),
             "box_mean":boxscale.mean_.tolist(),"box_scale":boxscale.scale_.tolist(),
             "box_coef":ridge.coef_.tolist(),"box_intercept":ridge.intercept_.tolist()}
    head=SpatialHead(payload)
    expected=lr.predict_proba(z)[:,1].reshape(len(grids),GRID*GRID)
    proposals=[head.propose(g) for g in grids]
    np.testing.assert_allclose([p["score"] for p in proposals],expected.max(axis=1),atol=1e-8,rtol=1e-8)
    assert [p["cell"] for p in proposals]==expected.argmax(axis=1).tolist()
    return payload,head,proposals,float(np.max(np.abs(np.array([p["score"] for p in proposals])-expected.max(axis=1))))


def ranking_metrics(head,vectors,labels):
    counts={label:{"n":0,"top1":0,"top3":0} for label in LABELS}
    for vector,label in zip(vectors,labels):
        result=head.classify(vector)
        if result["status"]!="abstain" or result["scientific_name"] is not None:
            raise ValueError("Experimental ranking accepted a label")
        names=[x["scientific_name"] for x in result["candidates"]]
        counts[label]["n"]+=1
        counts[label]["top1"]+=names[0]==label
        counts[label]["top3"]+=label in names
    return {"n":len(labels),"top1":sum(c["top1"] for c in counts.values()),
            "top3":sum(c["top3"] for c in counts.values()),"by_class":counts}


def run(selection,media,review_file,backbone,output):
    if output.exists():
        raise ValueError("Choose fresh output directory")
    rows,paths,keep,known=load_training(selection,media,review_file)
    start=time.perf_counter()
    model=load_backbone(backbone); pool=pooled_encoder(model); spatial=spatial_encoder(model)
    boxes=[normalized_box(rows[i]["bbox"],rows[i]["width"],rows[i]["height"]) for i in keep]
    with threadpool_limits(limits=4):
        grids=np.stack([spatial(open_rgb(paths[i])) for i in keep])
        lp,loc,proposals,lerr=fit_spatial(grids,boxes,keep)
        box_by_index={i:b for i,b in zip(keep,boxes)}
        prop_by_index={i:p for i,p in zip(keep,proposals)}
        full=[]; oracle=[]; learned=[]
        for i in known:
            rgb=open_rgb(paths[i])
            full.append(pool(rgb))
            oracle.append(pool(pixel_crop(rgb,box_by_index[i])))
            learned.append(pool(pixel_crop(rgb,prop_by_index[i]["box_xyxy_normalized"])))
        full=np.stack(full); oracle=np.stack(oracle); learned=np.stack(learned)
        labels=[rows[i]["label"] for i in known]
        fp,full_head,ferr=fit_rank(full,labels,known)
        cp,crop_head,cerr=fit_rank(oracle,labels,known)
        overlaps=[iou(b,p["box_xyxy_normalized"]) for b,p in zip(boxes,proposals)]
        # Run the actual single-image path and compare against batch training smoke.
        smoke=predict(open_rgb(paths[known[0]]),loc,crop_head,spatial,pool)
        assert smoke["status"]=="abstain"
        np.testing.assert_allclose([c["score"] for c in smoke["candidates"]],
                                   [c["score"] for c in crop_head.classify(learned[0])["candidates"]])
        result={"status":"training_only_mandatory_abstention","selection_sha256":SELECTED_SHA256,
                "review_sha256":REVIEW_SHA,"localizer_training_rows":len(keep),
                "localizer_training_locations":len({rows[i]["location"] for i in keep}),
                "localizer_training_species":dict(Counter(rows[i]["label"] for i in keep)),
                "paired_rank_training_rows":len(known),
                "paired_rank_training_locations":len({rows[i]["location"] for i in known}),
                "localizer_positive_cells":len(keep),"localizer_negative_cells":len(keep)*(GRID*GRID-1),
                "in_sample_only":True,"center_cell_correct":sum(center_target(b)[0]==p["cell"] for b,p in zip(boxes,proposals)),
                "iou_mean":float(np.mean(overlaps)),"iou_gte_half":sum(x>=.5 for x in overlaps),
                "in_sample_full":ranking_metrics(full_head,full,labels),
                "in_sample_oracle_crop":ranking_metrics(crop_head,oracle,labels),
                "in_sample_learned_crop":ranking_metrics(crop_head,learned,labels),
                "serialization_max_abs_errors":{"localizer":lerr,"full":ferr,"crop":cerr},
                "validation_predictions":0,"test_predictions":0,"automatic_identifications":0,
                "threshold":None,"feature_and_fit_seconds":time.perf_counter()-start}
    import torch,torchvision
    result["runtime"]={"numpy":np.__version__,"sklearn":sklearn.__version__,
                       "torch":torch.__version__,"torchvision":torchvision.__version__}
    output.mkdir()
    for name,data in (("localizer",lp),("full-head",fp),("crop-head",cp)):
        p=output/(name+".json")
        p.write_text(json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
        result[name+"_sha256"]=digest(p); result[name+"_bytes"]=p.stat().st_size
    (output/"metrics.json").write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("selection","media","review","backbone","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    run(a.selection,a.media,a.review,a.backbone,a.output)
