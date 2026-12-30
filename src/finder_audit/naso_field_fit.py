"""Local training-only numeric head builder; private review is an external gate.

No images are read, no encoder is loaded, no evaluation or calibration occurs.
Attestations bind reviewed bytes/declarations, not their scientific truth.
"""
import argparse
from collections import Counter
import csv
import io
import importlib.metadata
import json
from pathlib import Path
import tempfile
import warnings

import numpy as np

from .naso_field_head import (
    BACKBONE, BACKBONE_REVISION, BACKBONE_SHA256, FEATURES, PREPROCESS,
    SCHEMA, STATUS, NasoFieldError, NasoFieldHead, _array, _canonical,
    _digest, _expected_labels, _json, _read, _registration, _sha,
    MAX_REGISTRATION, MAX_JSON,
)
from .naso_field_manifest import audit_naso_field_manifest, FIELD_FIELDS, PROTOCOL
from .naso_manifest import SNAPSHOT

MAX_MANIFEST = 16 * 1024 * 1024
MAX_REVIEW = 32 * 1024 * 1024
MAX_FEATURES = 64 * 1024 * 1024
MAX_EVIDENCE = 64 * 1024 * 1024
MAX_ROWS = 20_000
REVIEW_SCHEMA = "finder-naso-field-private-review-v1"
FEATURE_SCHEMA = "finder-naso-field-train-features-v1"
FIT_SPEC = {"algorithm": "standard_scaler_logistic_regression", "solver": "lbfgs",
            "C": 1.0, "max_iter": 1000, "tol": 1e-6, "seed": 0,
            "threads": 1, "primary_per_capture": True}
REVIEW_FLAGS = ("pixel_rights_label_review_complete", "exact_duplicates_review_complete",
                "near_duplicates_review_complete", "cross_stage_duplicate_review_complete",
                "paired_test_views_review_complete", "representatives_selected_before_model_output")


def _keys(obj, fields, kind):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        raise NasoFieldError(f"Invalid {kind} schema")


def _check_equal(actual, expected, kind):
    if _canonical(actual) != _canonical(expected):
        raise NasoFieldError(f"Inconsistent {kind}")


def _read_rows(data):
    try:
        reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")), strict=True)
        if reader.fieldnames is None or set(reader.fieldnames) != set(FIELD_FIELDS) or len(reader.fieldnames) != len(FIELD_FIELDS):
            raise ValueError
        result = {}
        seen = set()
        for index, raw in enumerate(reader):
            if index >= MAX_ROWS or None in raw or any(v is None for v in raw.values()):
                raise ValueError
            row = {k: v.strip() for k, v in raw.items()}
            token = row["asset_id"]
            if not _sha(token) or token in seen:
                raise ValueError
            seen.add(token)
            if row["disposition"] == "included":
                result[token] = row
        return result
    except (ValueError, csv.Error, UnicodeError):
        raise NasoFieldError("Invalid or oversized private field manifest") from None


def _review_rows(review, rows):
    # Require every included asset, not just train. Exact original-byte reuse is
    # blocked even within one split; perceptual review remains an attestation.
    records = review["assets"]
    if not isinstance(records, list) or len(records) != len(rows):
        raise NasoFieldError("Incomplete private asset review coverage")
    seen, digests, primary = set(), set(), {}
    primary_captures = Counter()
    for record in records:
        _keys(record, ("asset_id", "original_sha256", "full_frame_sha256",
                       "fish_only_sha256", "background_only_sha256",
                       "primary_for_capture"), "private asset review")
        token = record["asset_id"]
        if not _sha(token) or token not in rows or token in seen:
            raise NasoFieldError("Mismatched private review asset coverage")
        seen.add(token)
        row = rows[token]
        if type(record["primary_for_capture"]) is not bool:
            raise NasoFieldError("Invalid representative declaration")
        original, full = record["original_sha256"], record["full_frame_sha256"]
        if not _sha(original) or not _sha(full) or row["full_frame_review"] != "verified":
            raise NasoFieldError("Missing verified full-frame review")
        paired = row["split"] == "test" and row["label_kind"] != "nonfish"
        fish, background = record["fish_only_sha256"], record["background_only_sha256"]
        if paired:
            if (not _sha(fish) or not _sha(background)
                    or len({full, fish, background}) != 3
                    or row["fish_only_review"] != "verified"
                    or row["background_only_review"] != "verified"):
                raise NasoFieldError("Incomplete reviewed paired test views")
        elif fish is not None or background is not None:
            raise NasoFieldError("Unexpected heldout-view digest")
        # Full frame may be original; the two derived views may never reuse
        # an original or another reviewed view, even in the same partition.
        local = {original, full}
        if paired:
            if original in (fish, background):
                raise NasoFieldError("Duplicate reviewed view")
            local.update((fish, background))
        if digests.intersection(local):
            raise NasoFieldError("Exact duplicate across reviewed assets")
        digests.update(local)
        if record["primary_for_capture"]:
            primary_captures[row["capture_group"]] += 1
            if row["split"] == "train":
                if row["label_kind"] != "target":
                    raise NasoFieldError("Heldout control cannot enter training")
                primary[token] = (int(row["aphia_id"]), full)
    if set(primary_captures) != {r["capture_group"] for r in rows.values()} or any(n != 1 for n in primary_captures.values()):
        raise NasoFieldError("Require exactly one prereviewed representative per capture")
    return primary


def _feature_rows(payload, primary):
    _keys(payload, ("schema", "backbone", "backbone_revision", "backbone_sha256",
                    "preprocess", "feature_dimension", "rows"), "private train features")
    _check_equal({k: payload[k] for k in payload if k != "rows"},
                 {"schema": FEATURE_SCHEMA, "backbone": BACKBONE,
                  "backbone_revision": BACKBONE_REVISION, "backbone_sha256": BACKBONE_SHA256,
                  "preprocess": PREPROCESS, "feature_dimension": FEATURES}, "feature encoder identity")
    records = payload["rows"]
    if not isinstance(records, list) or len(records) != len(primary):
        raise NasoFieldError("Train feature coverage differs from representative manifest")
    vectors = {}
    for record in records:
        _keys(record, ("asset_id", "split", "aphia_id", "image_sha256", "feature"),
              "private train feature row")
        token = record["asset_id"]
        if not _sha(token) or token not in primary or token in vectors or record["split"] != "train":
            raise NasoFieldError("Unexpected, duplicate or heldout feature asset")
        expected_label, image_hash = primary[token]
        if type(record["aphia_id"]) is not int or record["aphia_id"] != expected_label or record["image_sha256"] != image_hash:
            raise NasoFieldError("Feature label or image hash does not match reviewed manifest")
        vectors[token] = _array(record["feature"], (FEATURES,))
    # Sort only HMAC token; deterministic and independent of input row order.
    tokens = sorted(vectors)
    return np.vstack([vectors[t] for t in tokens]), np.array([primary[t][0] for t in tokens])


def _runtime_versions():
    try:
        return {name: importlib.metadata.version(name) for name in ("numpy", "scikit-learn", "scipy", "threadpoolctl")}
    except importlib.metadata.PackageNotFoundError:
        raise NasoFieldError("Optional local demo dependency unavailable; nothing installed") from None


def _fit(X, y, targets):
    try:
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        from sklearn.exceptions import ConvergenceWarning
        from threadpoolctl import threadpool_limits
    except ImportError:
        raise NasoFieldError("Optional local demo dependency unavailable; nothing installed") from None
    try:
        with threadpool_limits(limits=1), warnings.catch_warnings():
            warnings.simplefilter("error", ConvergenceWarning)
            scaler = StandardScaler().fit(X)
            estimator = LogisticRegression(solver="lbfgs", C=1.0, max_iter=1000,
                                           tol=1e-6, random_state=0).fit(scaler.transform(X), y)
    except (ValueError, FloatingPointError, ConvergenceWarning):
        raise NasoFieldError("Training failed or did not converge") from None
    if tuple(estimator.classes_.tolist()) != targets:
        raise NasoFieldError("Fitted class order differs from preregistration")
    return {"mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
            "coef": estimator.coef_.tolist(), "intercept": estimator.intercept_.tolist()}


def build_head(*, plan, rationale, manifest, review, review_sha256, evidence, features):
    """Build private artifact in memory only after all declared gates pass.

    Caller must obtain review_sha256 independently from actual private review.
    The external review evidence bytes are intentionally opaque, not inferred
    or fabricated by this module. No local files or remote resources are fetched.
    """
    targets, plan_sha, rationale_sha = _registration(plan, rationale)
    manifest_data = _read(manifest, MAX_MANIFEST, "private manifest")
    rows = _read_rows(manifest_data)
    review_data = _read(review, MAX_REVIEW, "private review")
    if not _sha(review_sha256) or _digest(review_data) != review_sha256:
        raise NasoFieldError("Private review must match independently pinned SHA-256")
    att = _json(review_data, "private review")
    _keys(att, ("schema", "plan_sha256", "rationale_sha256", "manifest_sha256",
                "evidence_sha256", "features_sha256", "fit_spec", "runtime_versions", "assets", *REVIEW_FLAGS),
          "private review")
    if any(att[flag] is not True for flag in REVIEW_FLAGS):
        raise NasoFieldError("Private pixel, rights, duplicates and paired-view review incomplete")
    feature_data = _read(features, MAX_FEATURES, "private training features")
    evidence_data = _read(evidence, MAX_EVIDENCE, "private external review evidence")
    _check_equal({k: att[k] for k in ("schema", "plan_sha256", "rationale_sha256",
                  "manifest_sha256", "features_sha256", "evidence_sha256", "fit_spec")},
                 {"schema": REVIEW_SCHEMA, "plan_sha256": plan_sha,
                  "rationale_sha256": rationale_sha, "manifest_sha256": _digest(manifest_data),
                  "features_sha256": _digest(feature_data), "evidence_sha256": _digest(evidence_data),
                  "fit_spec": FIT_SPEC}, "private review input binding")
    # Audit exactly the snapshot used by this builder, not a mutable file read.
    p_data = _read(plan, MAX_REGISTRATION, "field plan")
    r_data = _read(rationale, MAX_REGISTRATION, "field rationale")
    if _digest(p_data) != plan_sha or _digest(r_data) != rationale_sha:
        raise NasoFieldError("Preregistration changed during verification")
    try:
        with tempfile.TemporaryDirectory(prefix="finder-naso-private-") as folder:
            p, r, m = [Path(folder) / name for name in ("plan.json", "rationale.json", "manifest.csv")]
            for path, data in ((p, p_data), (r, r_data), (m, manifest_data)):
                path.write_bytes(data)
            audit = audit_naso_field_manifest(m, p, r)
    except (ValueError, OSError, csv.Error):
        raise NasoFieldError("Private metadata audit failed") from None
    if (audit["metadata_gate"] != "ready_for_private_pixel_review"
            or not audit["metadata_contract_ok"] or not audit["declared_support_ok"]
            or audit["declared_group_graph"]["cross_partition_components"]
            or not audit["test_matched_views"]["declared_complete_review"]):
        raise NasoFieldError("Private metadata support or paired-view gate blocked")
    primary = _review_rows(att, rows)
    X, y = _feature_rows(_json(feature_data, "private training features"), primary)
    versions = _runtime_versions()
    _check_equal(att["runtime_versions"], versions, "preregistered local fit runtime")
    numeric = _fit(X, y, targets)
    payload = {"schema": SCHEMA, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
               "plan_sha256": plan_sha, "rationale_sha256": rationale_sha,
               "backbone": BACKBONE, "backbone_revision": BACKBONE_REVISION,
               "backbone_sha256": BACKBONE_SHA256, "feature_dimension": FEATURES,
               "preprocess": PREPROCESS, "labels": _expected_labels(targets),
               "status": STATUS, "threshold": None, **numeric}
    NasoFieldHead(payload, targets, plan_sha, rationale_sha)
    head_bytes = (_canonical(payload) + "\n").encode()
    if len(head_bytes) > MAX_JSON:
        raise NasoFieldError("Numeric head exceeds artifact bound")
    # This receipt is private: binds inputs to output without adding new fields
    # to the numeric head. No per-record output, and no calibration or metrics.
    receipt = {"schema": "finder-naso-field-fit-private-receipt-v1",
               "head_sha256": _digest(head_bytes), "review_sha256": review_sha256,
               "manifest_sha256": att["manifest_sha256"], "features_sha256": att["features_sha256"],
               "evidence_sha256": att["evidence_sha256"], "plan_sha256": plan_sha,
               "rationale_sha256": rationale_sha, "fit_spec": FIT_SPEC,
               "runtime_versions": versions,
               "status": STATUS, "threshold": None}
    summary = {"status": STATUS, "threshold": None, "training_representatives": len(y),
               "target_count": len(targets), "heldout_features_fitted": 0,
               "review_declarations_bound": True, "review_truth_verified_by_builder": False,
               "scientific_accuracy_measured": False, "scientific_validation": False}
    return head_bytes, receipt, summary


def main(argv=None):
    import os
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("plan", "rationale", "manifest", "review", "evidence", "features"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--private-output", required=True, type=Path,
                        help="New local private directory; never publish numeric artifact or receipt automatically")
    args = vars(parser.parse_args(argv))
    output = args.pop("private_output")
    try:
        head, receipt, summary = build_head(**args)
        output.mkdir(mode=0o700, parents=False, exist_ok=False)
        for name, data in (("head.json", head), ("receipt.json", (_canonical(receipt) + "\n").encode())):
            with os.fdopen(os.open(output / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(data)
    except (NasoFieldError, OSError, ValueError, RecursionError, OverflowError):
        parser.exit(2, "Naso field fit blocked: invalid inputs, review, support or output. No validation result.\n")
    print(json.dumps(summary, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
