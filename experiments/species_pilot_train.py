"""Train the registered species head only after a complete private media review."""
import argparse
from collections import Counter
import json
from pathlib import Path
import platform
import time

import numpy as np
from PIL import Image
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from finder_audit.species_engine import (BACKBONE_NAME, BACKBONE_SHA256, LABELS,
                                         SCHEMA, SpeciesHead, encoder)
from species_pilot_media import load_selection, inspect_image, SELECTED_SHA256
from species_pilot_selection import digest

GRID = tuple(i/100 for i in range(50, 100, 5)) + (0.99,)


def retained_indices(rows, decisions, pairs=(), pair_decisions=()):
    if len(decisions) != len(rows):
        raise ValueError("Incomplete photo review")
    rejected = {"possible_label_mismatch", "multiple_animals", "unclear_or_obscured",
                "person_or_privacy_concern"}
    retained = set()
    for i, (row, decision) in enumerate(zip(rows, decisions)):
        expected = ("visible_empty_no_person" if row["label"] == "empty"
                    else "visible_annotated_animal_no_person")
        if decision == expected:
            retained.add(i)
        elif decision not in rejected:
            raise ValueError("Invalid or unresolved photo decision")
    if len(pairs) != len(pair_decisions):
        raise ValueError("Incomplete retained candidate review")
    for pair, decision in zip(pairs, pair_decisions):
        if (len(pair) != 2 or not all(type(i) is int and 1 <= i <= len(rows) for i in pair)
                or pair[0] >= pair[1] or rows[pair[0]-1]["split"] == rows[pair[1]-1]["split"]
                or decision not in {"distinct_visible_content", "uncertain", "duplicate"}):
            raise ValueError("Invalid candidate evidence")
        if decision != "distinct_visible_content":
            retained.difference_update(i-1 for i in pair)
    result = []
    counts = Counter((rows[i]["split"], rows[i]["label"]) for i in retained)
    for split, minimum in (("train", 24), ("val", 4), ("test", 6)):
        quota = min(counts[split, label] for label in LABELS)
        if quota < minimum:
            raise ValueError(f"Reviewed {split} minimum failed: {quota} per class < {minimum}")
        caps = dict.fromkeys(LABELS, quota)
        if split != "train":
            from species_pilot_selection import UNKNOWN
            for label in UNKNOWN[split]:
                if counts[split, label] < 6:
                    raise ValueError(f"Reviewed {split} unknown support failed")
                caps[label] = counts[split, label]
            if counts[split, "empty"] < 12:
                raise ValueError(f"Reviewed {split} empty support failed")
            caps["empty"] = counts[split, "empty"]
        for i in sorted(retained):
            row = rows[i]
            if row["split"] == split and caps.get(row["label"], 0) > 0:
                result.append(i)
                caps[row["label"]] -= 1
    return result


def verify_review(rows, media, review_file):
    summary = json.loads((media / "summary.json").read_text())
    details_path = media / "private-preflight.json"
    details = json.loads(details_path.read_text())
    review = json.loads(review_file.read_text())
    if (summary["selection_sha256"] != SELECTED_SHA256 or
            details["selection_sha256"] != SELECTED_SHA256 or
            summary["private_preflight_sha256"] != digest(details_path) or
            review.get("preflight_sha256") != digest(details_path) or
            review.get("completed_before_predictions") is not True or
            summary["search_complete"] is not True or
            any(summary["exact_duplicate_groups"].values())):
        raise ValueError("Missing or inconsistent pre-prediction preflight")
    decisions = review.get("photo_decisions", [])
    # Check support even before reviewing pairs. A failure cannot be repaired by
    # excluding further images, and must not lead to classifier predictions.
    retained_indices(rows, decisions)
    cleared = {i+1 for i, d in enumerate(decisions) if d.startswith("visible_")}
    if len(details["pairs"]) != summary["candidate_union"]:
        raise ValueError("Candidate preflight support mismatch")
    pairs = [pair for pair in details["pairs"] if set(pair) <= cleared]
    if review.get("candidate_pairs") != pairs:
        raise ValueError("Incomplete retained candidate evidence")
    keep = retained_indices(rows, decisions, pairs, review.get("candidate_decisions", []))
    if len(details["hashes"]) != len(rows):
        raise ValueError("Photo hash support mismatch")
    paths = [media / "photos" / f"{i:04d}.jpg" for i in range(1, len(rows)+1)]
    for path, row, expected_hash in zip(paths, rows, details["hashes"]):
        if inspect_image(path, row) != expected_hash:
            raise ValueError("Media bytes changed after review")
    import hashlib
    derived = hashlib.sha256(json.dumps(keep, separators=(",", ":")).encode()).hexdigest()
    return [rows[i] for i in keep], [paths[i] for i in keep], {
        "preflight_sha256": digest(details_path), "review_sha256": digest(review_file),
        "derived_cohort_sha256": derived, "reviewed_photos": len(rows),
        "retained_photos": len(keep), "photo_decisions": dict(Counter(decisions)),
        "reviewed_candidates": len(pairs)}


def choose_threshold(known, unknown, empty, known_correct):
    """Use only validation outcomes, never test labels or test scores."""
    if not len(known) or not len(unknown) or not len(empty) or len(known) != len(known_correct):
        raise ValueError("Insufficient validation support")
    results = []
    for threshold in GRID:
        accepted = known >= threshold
        n = int(accepted.sum())
        correct = int((accepted & known_correct).sum())
        u = int((unknown >= threshold).sum())
        e = int((empty >= threshold).sum())
        passes = n > 0 and 10*correct >= 9*n and 10*u <= len(unknown) and 10*e <= len(empty)
        results.append({"threshold": threshold, "known_accepted": n, "known_correct": correct,
                        "unknown_accepted": u, "empty_accepted": e, "passes": passes})
    viable = [r for r in results if r["passes"]]
    best = max(viable, key=lambda r: (r["known_accepted"], r["threshold"])) if viable else None
    return best["threshold"] if best else None, results


def metrics(rows, scores, threshold):
    labels = list(LABELS)
    ordering = np.argsort(-scores, axis=1, kind="stable")
    predictions = [labels[i] for i in ordering[:, 0]]
    accepted = scores.max(axis=1) >= threshold if threshold is not None else np.zeros(len(rows), bool)
    known = [i for i, r in enumerate(rows) if r["label"] in LABELS]
    per_class = {}
    for label in LABELS:
        indices = [i for i in known if rows[i]["label"] == label]
        per_class[label] = {"n": len(indices),
                            "correct": sum(predictions[i] == label for i in indices),
                            "top3_correct": sum(label in [labels[j] for j in ordering[i, :3]] for i in indices),
                            "accepted": sum(bool(accepted[i]) for i in indices),
                            "accepted_correct": sum(bool(accepted[i]) and predictions[i] == label for i in indices),
                            "confusion": dict(Counter(predictions[i] for i in indices))}
    unknown = {}
    for label in sorted({r["label"] for r in rows} - set(LABELS)):
        indices = [i for i, r in enumerate(rows) if r["label"] == label]
        unknown[label] = {"n": len(indices), "false_accepted": sum(bool(accepted[i]) for i in indices)}
    return {"known": {"n": len(known), "correct": sum(v["correct"] for v in per_class.values()),
                      "top3_correct": sum(v["top3_correct"] for v in per_class.values()),
                      "accepted": sum(v["accepted"] for v in per_class.values()),
                      "accepted_correct": sum(v["accepted_correct"] for v in per_class.values())},
            "per_class": per_class, "unknown_or_empty": unknown}


def raw(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB").resize((48, 48), Image.Resampling.BILINEAR),
                          dtype=np.float32).flatten()/255


def fit(train, labels, scaled=True):
    scaler = StandardScaler().fit(train) if scaled else None
    X = scaler.transform(train) if scaled else train
    model = LogisticRegression(C=1, max_iter=1000, random_state=42).fit(X, labels)
    if tuple(model.classes_) != LABELS or np.any(model.n_iter_ >= 1000):
        raise ValueError("Unexpected class order or nonconverged fit")
    return model, scaler


def run(selection, media, review, checkpoint, output):
    if output.exists():
        raise ValueError("Choose a new output directory")
    rows = load_selection(selection)
    rows, paths, proof = verify_review(rows, media, review)
    feature = encoder(checkpoint)
    train = np.array([i for i, r in enumerate(rows) if r["split"] == "train"])
    val = np.array([i for i, r in enumerate(rows) if r["split"] == "val"])
    test = np.array([i for i, r in enumerate(rows) if r["split"] == "test"])
    start = time.perf_counter()
    # Extraction has a frozen upstream transform. Learned preprocessing sees train only.
    vectors = np.stack([feature(path) for path in paths])
    seconds = time.perf_counter()-start
    labels = [rows[i]["label"] for i in train]
    with threadpool_limits(limits=4):
        estimator, scaler = fit(vectors[train], labels)
        raw_vectors = np.stack([raw(path) for path in paths])
        raw_model, _ = fit(raw_vectors[train], labels, scaled=False)
        val_p = estimator.predict_proba(scaler.transform(vectors[val]))
        known = np.array([rows[i]["label"] in LABELS for i in val])
        empty = np.array([rows[i]["label"] == "empty" for i in val])
        correct = np.array([LABELS[j] == rows[i]["label"] for i, j in zip(val, val_p.argmax(axis=1))])
        threshold, trials = choose_threshold(val_p[known].max(axis=1), val_p[~known & ~empty].max(axis=1),
                                             val_p[empty].max(axis=1), correct[known])
        payload = {"schema": SCHEMA, "backbone": BACKBONE_NAME, "backbone_sha256": BACKBONE_SHA256,
                   "labels": list(LABELS), "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                   "coef": estimator.coef_.tolist(), "intercept": estimator.intercept_.tolist(),
                   "threshold": threshold, "selection_sha256": SELECTED_SHA256,
                   "preflight_sha256": proof["preflight_sha256"]}
        head = SpeciesHead(payload)
        test_p = np.stack([head.scores(vectors[i]) for i in test])
        sklearn_p = estimator.predict_proba(scaler.transform(vectors[test]))
        np.testing.assert_allclose(test_p, sklearn_p, atol=1e-6, rtol=1e-6)
        raw_p = raw_model.predict_proba(raw_vectors[test])
    test_rows = [rows[i] for i in test]
    output.mkdir(parents=True)
    artifact = output / "species-head.json"
    artifact.write_text(json.dumps(payload, sort_keys=True, separators=(",", ":"))+"\n")
    import torch
    import torchvision
    results = {"scope": "six WCS source taxon labels; non-Brazil camera-trap pilot",
               "selection_sha256": SELECTED_SHA256, "review": proof, "threshold": threshold,
               "validation_trials": trials,
               "test": metrics(test_rows, test_p, threshold),
               "raw_baseline_closed_set_only": metrics(test_rows, raw_p, None),
               "balanced_frequency_baseline_closed_set_only": metrics(test_rows, np.full_like(test_p, 1/len(LABELS)), None),
               "feature_extraction_seconds": seconds, "photos": len(rows),
               "head_bytes": artifact.stat().st_size, "head_sha256": digest(artifact),
               "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                           "sklearn": sklearn.__version__, "torch": torch.__version__,
                           "torchvision": torchvision.__version__},
               "pretraining_overlap": "unknown"}
    (output / "metrics.json").write_text(json.dumps(results, indent=2, sort_keys=True)+"\n")
    print(json.dumps(results["test"], indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("selection", "media", "review", "backbone", "output"):
        p.add_argument("--"+key, required=True, type=Path)
    a = p.parse_args()
    run(a.selection, a.media, a.review, a.backbone, a.output)
