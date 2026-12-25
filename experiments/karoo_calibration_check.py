"""Independent reference check on the locked Karoo score exports, never images or IDs in output."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from sklearn.metrics import log_loss

HERE = Path(__file__).resolve().parent


def rows(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-12)


def reference(y, p, report):
    # Deliberately does not call Finder's scoring helper. Pooling is performed
    # independently from the local CSV and uses the complete common support.
    top = p.argmax(axis=1)
    p = p / p.sum(axis=1, keepdims=True)
    confidence = p[np.arange(len(y)), top]
    true_probability = p[np.arange(len(y)), y]
    correct = top == y
    assert report["events"] == len(y)
    check(report["mean_confidence"], confidence.mean())
    check(report["accuracy"], correct.mean())
    check(report["confidence_minus_accuracy"], confidence.mean() - correct.mean())
    check(report["multiclass_brier"], np.square(p - np.eye(p.shape[1])[y]).sum(axis=1).mean())
    zero = int((true_probability == 0).sum())
    assert report["zero_true_probability_events"] == zero
    if zero:
        assert report["mean_negative_log_likelihood"] is None
    else:
        check(report["mean_negative_log_likelihood"], -np.log(true_probability).mean())
        # sklearn clips at machine epsilon; only check it when no clipping applies.
        if true_probability.min() > np.finfo(p.dtype).eps:
            check(report["mean_negative_log_likelihood"], log_loss(y, p, labels=list(range(p.shape[1]))))
    assert len(report["confidence_bins"]) == 10
    error = 0.
    for i, bin_ in enumerate(report["confidence_bins"]):
        lo, hi = i / 10, (i + 1) / 10
        assert (bin_["lower"], bin_["upper"]) == (lo, hi)
        sel = (confidence >= lo) & ((confidence < hi) if i < 9 else (confidence <= hi))
        assert bin_["events"] == int(sel.sum())
        if sel.any():
            check(bin_["mean_confidence"], confidence[sel].mean())
            check(bin_["accuracy"], correct[sel].mean())
            error += sel.mean() * abs(confidence[sel].mean() - correct[sel].mean())
        else:
            assert bin_["mean_confidence"] is None and bin_["accuracy"] is None
    check(report["top_label_ece"], error)


def verify(directory):
    a = directory / "private-score-inputs/raw_pixels"
    b = directory / "private-score-inputs/resnet50_frozen"
    for model, prior_name in ((a, "RAW"), (b, "RESNET")):
        prior = json.loads((HERE / f"KAROO_SEQUENCE_SCORE_{prior_name}_METRICS.json").read_text())
        for key, name in (("metadata", "events.csv"), ("frames", "frames.csv"),
                          ("scores", "scores.csv"), ("class_order", "classes.json")):
            assert digest(model / name) == prior["source_sha256"][key]
    for name in ("events.csv", "frames.csv", "classes.json"):
        assert (a / name).read_bytes() == (b / name).read_bytes()
    baseline_path = directory / "paired-sequence/paired_sequence_scores.json"
    default_digest = digest(baseline_path)
    assert baseline_path.read_bytes() == (HERE / "KAROO_PAIRED_SEQUENCE_METRICS.json").read_bytes()
    paired_path = directory / "paired-calibration/paired_sequence_scores.json"
    paired = json.loads(paired_path.read_text())
    before = json.loads(paired_path.read_text())
    calibration = {k: v.pop("calibration") for k, v in before["metrics_by_scope"].items()}
    assert before == json.loads(baseline_path.read_text())
    singles = {}
    for model, path, prior_name in (("first", "raw-calibration", "RAW"), ("second", "resnet-calibration", "RESNET")):
        s = json.loads((directory / path / "sequence_scores.json").read_text())
        single = {k: v.pop("calibration") for k, v in s["metrics_by_scope"].items()}
        assert s == json.loads((HERE / f"KAROO_SEQUENCE_SCORE_{prior_name}_METRICS.json").read_text())
        singles[model] = single
    labels = json.loads((a / "classes.json").read_text())["labels"]
    events = rows(a / "events.csv")
    frames = {row["frame_id"]: row["event_id"] for row in rows(a / "frames.csv")}
    train = {row["group"] for row in events if row["split"] == "train"}
    vectors = []
    for model in (a, b):
        members = defaultdict(list)
        for row in sorted(rows(model / "scores.csv"), key=lambda r: r["frame_id"]):
            members[frames[row["frame_id"]]].append(json.loads(row["probabilities"]))
        assert len(members) == len(events) and all(len(v) == 3 for v in members.values())
        vectors.append({key: np.mean(v, axis=0) for key, v in members.items()})
    for scope, quality in calibration.items():
        selected = [row for row in events if row["split"] == "test" and
                    (scope == "test" or (row["group"] in train) == (scope == "test_known_groups"))]
        y = np.array([labels.index(row["label"]) for row in selected])
        for model, v in zip(("first", "second"), vectors):
            p = np.array([v[row["event_id"]] for row in selected])
            reference(y, p, quality[model])
            assert quality[model] == singles[model][scope]
        for field, value in quality["second_minus_first"].items():
            x, y = quality["first"][field], quality["second"][field]
            if x is None or y is None:
                assert value is None
            else:
                check(value, y - x)
    for run in ("paired-calibration", "raw-calibration", "resnet-calibration"):
        reports = [directory / run / ("paired_sequence_scores.json" if run.startswith("paired") else "sequence_scores.json"),
                   directory / run / "report.html", directory / (run + "-en") / "report.html"]
        for report in reports:
            text = report.read_text(encoding="utf-8")
            for row in events:
                assert all(row[k] not in text for k in ("event_id","group","label"))
            assert all(frame not in text for frame in frames)
    # A real incomplete export must not produce calibration or partial metrics.
    with tempfile.TemporaryDirectory(prefix="finder-calibration-negative-") as tmp:
        temp = Path(tmp)
        missing = temp / "missing.csv"
        with (b / "scores.csv").open(encoding="utf-8", newline="") as original:
            reader = csv.reader(original)
            header = next(reader)
            next(reader)
            with missing.open("w", encoding="utf-8", newline="") as target:
                writer = csv.writer(target)
                writer.writerow(header)
                writer.writerows(reader)
        out = temp / "out"
        run = subprocess.run([sys.executable, "-m", "finder_audit", "paired-sequence-scores",
                              "--metadata", str(a / "events.csv"), "--frames", str(a / "frames.csv"),
                              "--first", str(a / "scores.csv"), "--second", str(missing),
                              "--class-order", str(a / "classes.json"), "--calibration", "--output", str(out)],
                             capture_output=True, text=True, check=False)
        assert run.returncode != 0 and "Missing declared frame predictions" in run.stderr
        assert json.loads((out / "run.json").read_text())["status"] == "FAILED"
        assert not (out / "paired_sequence_scores.json").exists() and not (out / "report.html").exists()
    print(json.dumps({
        "source_hashes_match_both_prior_reports": True,
        "default_paired_report_byte_identical": True,
        "default_paired_sha256": default_digest,
        "only_calibration_added_to_single_and_paired_reports": True,
        "independent_numpy_and_sklearn_references_agree": True,
        "single_and_paired_scope_calibration_agree": True,
        "missing_real_frame_prediction_rejected": True,
        "bilingual_aggregate_reports_exclude_source_identifiers": True,
        "calibration_report_sha256": digest(paired_path),
        "calibration_by_scope": calibration,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, required=True)
    verify(parser.parse_args().directory)
