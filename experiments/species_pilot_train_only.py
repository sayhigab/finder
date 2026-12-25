"""Fit an unvalidated species ranking head using reviewed training photos only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np
import sklearn
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import BACKBONE_NAME, BACKBONE_SHA256, LABELS, SCHEMA, SpeciesHead, encoder
from species_pilot_media import SELECTED_SHA256, load_selection, inspect_image
from species_pilot_selection import digest
from species_pilot_train import fit


def train_indices(rows, decisions, hashes):
    if len(rows) != len(decisions) or len(rows) != len(hashes):
        raise ValueError("Review and hashes must bind to original cohort")
    accepted = {i for i,row in enumerate(rows) if row["split"] == "train"
                and row["label"] in LABELS and decisions[i] == "visible_annotated_animal_no_person"}
    duplicate = set()
    for key in ("file_sha256", "pixel_sha256"):
        grouped = defaultdict(list)
        for i in accepted:
            grouped[hashes[i][key]].append(i)
        duplicate.update(i for group in grouped.values() if len(group)>1 for i in group)
    accepted -= duplicate
    count = Counter(rows[i]["label"] for i in accepted)
    quota = min(count[label] for label in LABELS)
    if quota < 24:
        raise ValueError("Insufficient unique reviewed training photos")
    limits = dict.fromkeys(LABELS,quota)
    selected = []
    for i in sorted(accepted):
        label = rows[i]["label"]
        if limits[label]:
            selected.append(i)
            limits[label] -= 1
    return selected, len(duplicate)


def run(selection,media,review_file,checkpoint,output):
    if output.exists():
        raise ValueError("Choose new output directory")
    rows = load_selection(selection)
    private = media/"private-preflight.json"
    details = json.loads(private.read_text())
    review = json.loads(review_file.read_text())
    if (details["selection_sha256"] != SELECTED_SHA256 or
            review.get("selection_sha256") != SELECTED_SHA256 or
            review.get("preflight_sha256") != digest(private) or
            review.get("completed_before_predictions") is not True):
        raise ValueError("Mismatched review or selection")
    selected,duplicates = train_indices(rows,review["photo_decisions"],details["hashes"])
    feature = encoder(checkpoint)
    paths = [media/"photos"/f"{i+1:04d}.jpg" for i in selected]
    labels = [rows[i]["label"] for i in selected]
    assert all(rows[i]["split"]=="train" for i in selected)
    for i,path in zip(selected,paths):
        if inspect_image(path,rows[i]) != details["hashes"][i]:
            raise ValueError("Training media changed after review")
    start = time.perf_counter()
    vectors = np.stack([feature(path) for path in paths])
    with threadpool_limits(limits=4):
        estimator,scaler = fit(vectors,labels)
        payload = {"schema":SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                   "labels":list(LABELS),"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),
                   "coef":estimator.coef_.tolist(),"intercept":estimator.intercept_.tolist(),
                   "threshold":None,"status":"unvalidated_training_only",
                   "selection_sha256":SELECTED_SHA256,
                   "preflight_sha256":digest(private),"review_sha256":digest(review_file),
                   "train_subset_sha256":hashlib.sha256(json.dumps(selected,separators=(",",":")).encode()).hexdigest()}
        numerical_head = SpeciesHead(payload)
        reference = estimator.predict_proba(scaler.transform(vectors))
        actual = np.stack([numerical_head.scores(v) for v in vectors])
        np.testing.assert_allclose(actual,reference,atol=1e-6,rtol=1e-6)
        assert all(numerical_head.classify(v)["status"]=="abstain" for v in vectors)
    elapsed = time.perf_counter()-start
    output.mkdir(parents=True)
    head = output/"species-head-training-only.json"
    head.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n")
    import torch
    import torchvision
    summary = {"status":"unvalidated_training_only_mandatory_abstention",
               "training_photos":len(selected),"training_support":dict(Counter(labels)),
               "training_location_count":len({rows[i]["location"] for i in selected}),
               "duplicate_train_rows_excluded":duplicates,"train_subset_sha256":payload["train_subset_sha256"],
               "selection_sha256":SELECTED_SHA256,"preflight_sha256":payload["preflight_sha256"],
               "review_sha256":payload["review_sha256"],"head_sha256":digest(head),
               "head_bytes":head.stat().st_size,"threshold":None,
               "validation_images_used_for_fit":0,"test_images_used_for_fit":0,
               "validation_predictions":0,"test_predictions":0,
               "serialization_max_abs_error":float(np.max(np.abs(actual-reference))),
               "feature_extraction_and_fit_seconds":elapsed,
               "runtime":{"python":platform.python_version(),"numpy":np.__version__,
                          "sklearn":sklearn.__version__,"torch":torch.__version__,
                          "torchvision":torchvision.__version__}}
    (output/"metrics.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("selection","media","review","backbone","output"):
        p.add_argument("--"+key,required=True,type=Path)
    a=p.parse_args()
    run(a.selection,a.media,a.review,a.backbone,a.output)
