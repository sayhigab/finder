"""Prospective F1 calibration and untouched-test evaluation, never a release gate."""
import argparse
from collections import Counter, defaultdict
import csv
import json
import math
import os
from pathlib import Path
import tempfile

import numpy as np

from . import naso_field_fit as fit
from . import naso_field_head as h
from .naso_field_manifest import (
    audit_naso_field_manifest, _group_components, _row_bucket, CONTROL_BUCKETS,
    LITURATUS, ELEGANS,
)

EVAL_SPEC = {
    "schema": "finder-naso-field-evaluation-spec-v1", "score": "top1_minus_top2_raw_logit",
    "tie": "always_abstain", "acceptance": "margin_greater_or_equal_positive_threshold",
    "threshold_grid": "all_distinct_positive_validation_margins",
    "minimum_target_coverage": 0.8, "minimum_global_top1": 0.8,
    "minimum_macro_top1": 0.8, "maximum_each_negative_acceptance": 0.1,
    "selection_order": ["max_macro_top1", "max_global_top1",
                        "min_max_negative_acceptance", "max_threshold"],
    "bootstrap_replicates": 2000, "bootstrap_seed": 0,
    "bootstrap_unit": "global_declared_transitive_component",
    "maximum_invalid_fraction": 0.05,
    "context_diagnostic": "closed_set_macro_top1_on_identical_paired_test_targets",
    "context_fish_drop_pp": 10, "context_background_above_chance_pp": 10,
    "context_full_minus_background_pp": 20,
}
APPROVAL = "finder-naso-field-evaluation-private-approval-v1"
FEATURE_SCHEMA = "finder-naso-field-heldout-features-v1"
CAL_SCHEMA = "finder-naso-field-calibration-private-v1"
RECEIPT = "finder-naso-field-fit-private-receipt-v1"
VIEWS = ("full_frame", "fish_only", "background_only")
MAX_ARTIFACT = 1_000_000


def _pinned(path, expected, bound, kind):
    data = h._read(path, bound, kind)
    if not h._sha(expected) or h._digest(data) != expected:
        raise h.NasoFieldError(f"Missing or mismatched independent {kind} SHA-256 pin")
    return data


def _context(*, plan, rationale, manifest, review, review_sha256, evidence,
             train_features, head, receipt, receipt_sha256):
    targets, plan_sha, rationale_sha = h._registration(plan, rationale)
    receipt_data = _pinned(receipt, receipt_sha256, MAX_ARTIFACT, "fit receipt")
    rec = h._json(receipt_data, "fit receipt")
    fit._keys(rec, ("schema", "head_sha256", "review_sha256", "manifest_sha256",
                    "features_sha256", "evidence_sha256", "plan_sha256",
                    "rationale_sha256", "fit_spec", "runtime_versions", "status",
                    "threshold"), "fit receipt")
    review_data = _pinned(review, review_sha256, fit.MAX_REVIEW, "review")
    att = h._json(review_data, "private review")
    fit._keys(att, ("schema", "plan_sha256", "rationale_sha256", "manifest_sha256",
                    "evidence_sha256", "features_sha256", "fit_spec",
                    "runtime_versions", "assets", *fit.REVIEW_FLAGS), "private review")
    if any(att[flag] is not True for flag in fit.REVIEW_FLAGS):
        raise h.NasoFieldError("External review declarations incomplete")
    m = h._read(manifest, fit.MAX_MANIFEST, "manifest")
    p = h._read(plan, h.MAX_REGISTRATION, "plan")
    r = h._read(rationale, h.MAX_REGISTRATION, "rationale")
    e = h._read(evidence, fit.MAX_EVIDENCE, "review evidence")
    tr = h._read(train_features, fit.MAX_FEATURES, "training features")
    expected = {"plan_sha256": plan_sha, "rationale_sha256": rationale_sha,
                "manifest_sha256": h._digest(m), "evidence_sha256": h._digest(e),
                "features_sha256": h._digest(tr), "fit_spec": fit.FIT_SPEC,
                "runtime_versions": fit._runtime_versions()}
    if h._digest(p) != plan_sha or h._digest(r) != rationale_sha:
        raise h.NasoFieldError("Preregistration changed")
    fit._check_equal({k: att[k] for k in expected}, expected, "review binding")
    fit._check_equal(att["schema"], fit.REVIEW_SCHEMA, "review schema")
    fit._check_equal({k: rec[k] for k in expected}, expected, "fit receipt binding")
    fit._check_equal({k: rec[k] for k in ("schema", "review_sha256", "status", "threshold")},
                     {"schema": RECEIPT, "review_sha256": review_sha256, "status": h.STATUS,
                      "threshold": None}, "unvalidated head receipt")
    data = _pinned(head, rec["head_sha256"], h.MAX_JSON, "numeric head")
    model = h.NasoFieldHead(h._json(data, "numeric head"), targets, plan_sha, rationale_sha)
    rows = fit._read_rows(m)
    try:
        with tempfile.TemporaryDirectory(prefix="finder-naso-eval-private-") as folder:
            paths = [Path(folder) / x for x in ("plan.json", "rationale.json", "manifest.csv")]
            for path, raw in zip(paths, (p, r, m)):
                path.write_bytes(raw)
            audit = audit_naso_field_manifest(paths[2], paths[0], paths[1])
    except (OSError, ValueError, csv.Error):
        raise h.NasoFieldError("Private metadata audit failed") from None
    if (audit["metadata_gate"] != "ready_for_private_pixel_review"
            or not audit["metadata_contract_ok"] or not audit["declared_support_ok"]
            or audit["declared_group_graph"]["cross_partition_components"]
            or not audit["test_matched_views"]["declared_complete_review"]):
        raise h.NasoFieldError("Metadata or paired-view gate blocked")
    train_primary = fit._review_rows(att, rows)
    # Verify exact training row/image bindings again, without fitting.
    fit._feature_rows(h._json(tr, "train features"), train_primary)
    components, _ = _group_components(list(rows.values()))
    group = dict(zip(rows, components))
    primary = {rec["asset_id"]: rec for rec in att["assets"] if rec["primary_for_capture"]}
    return {"targets": targets, "model": model, "rows": rows, "primary": primary,
            "train_labels": tuple(label for label, _ in train_primary.values()),
            "group": group, "audit": audit, "receipt_sha256": receipt_sha256,
            "head_sha256": rec["head_sha256"], "review_sha256": review_sha256}


def _approval(path, sha256, evidence_path, stage, ctx, calibration_sha256=None):
    # Crucially this occurs before reading the heldout feature file. An
    # independently pinned external approval binds the digest in advance.
    raw = _pinned(path, sha256, MAX_ARTIFACT, "evaluation approval")
    app = h._json(raw, "evaluation approval")
    fit._keys(app, ("schema", "stage", "review_sha256", "receipt_sha256",
                    "head_sha256", "feature_sha256", "approval_evidence_sha256",
                    "calibration_sha256", "evaluation_spec", "approval_effective",
                    "partition_not_previously_inspected_for_selection"), "evaluation approval")
    expected = {"schema": APPROVAL, "stage": stage,
                "review_sha256": ctx["review_sha256"], "receipt_sha256": ctx["receipt_sha256"],
                "head_sha256": ctx["head_sha256"], "calibration_sha256": calibration_sha256,
                "evaluation_spec": EVAL_SPEC, "approval_effective": True,
                "partition_not_previously_inspected_for_selection": True}
    fit._check_equal({k: app[k] for k in expected}, expected, "external stage approval")
    _pinned(evidence_path, app["approval_evidence_sha256"], fit.MAX_EVIDENCE, "approval evidence")
    if not h._sha(app["feature_sha256"]):
        raise h.NasoFieldError("Heldout feature digest must be pinned before access")
    return app


def _heldout(data, stage, ctx):
    payload = h._json(data, "heldout features")
    fit._keys(payload, ("schema", "backbone", "backbone_revision", "backbone_sha256",
                        "preprocess", "feature_dimension", "rows"), "heldout features")
    fit._check_equal({k: payload[k] for k in payload if k != "rows"},
                     {"schema": FEATURE_SCHEMA, "backbone": h.BACKBONE,
                      "backbone_revision": h.BACKBONE_REVISION, "backbone_sha256": h.BACKBONE_SHA256,
                      "preprocess": h.PREPROCESS, "feature_dimension": h.FEATURES}, "encoder identity")
    expected = {}
    for token, record in ctx["primary"].items():
        row = ctx["rows"][token]
        if row["split"] != stage:
            continue
        views = VIEWS if stage == "test" and row["label_kind"] != "nonfish" else VIEWS[:1]
        for view in views:
            expected[token, view] = record[view + "_sha256"]
    records = payload["rows"]
    if not isinstance(records, list) or len(records) != len(expected):
        raise h.NasoFieldError("Heldout feature coverage differs from reviewed representatives")
    logits = {}
    for record in records:
        fit._keys(record, ("asset_id", "split", "view", "label_kind", "aphia_id",
                           "image_sha256", "feature"), "heldout feature row")
        token, view = record["asset_id"], record["view"]
        if not h._sha(token) or not isinstance(view, str):
            raise h.NasoFieldError("Invalid heldout asset or view")
        key = token, view
        if key not in expected or key in logits or record["split"] != stage:
            raise h.NasoFieldError("Unexpected heldout asset, split, or view")
        row = ctx["rows"][token]
        label = int(row["aphia_id"]) if row["aphia_id"] else None
        fit._check_equal({"kind": record["label_kind"], "id": record["aphia_id"],
                          "image": record["image_sha256"]},
                         {"kind": row["label_kind"], "id": label, "image": expected[key]},
                         "heldout row label and reviewed image")
        logits[key] = ctx["model"].raw_logits(h._array(record["feature"], (h.FEATURES,)))
    result = []
    for token in sorted({key[0] for key in logits}):
        row = ctx["rows"][token]
        bucket = _row_bucket(row)
        result.append({"bucket": bucket, "component": ctx["group"][token],
                       "site": row["site_group"],
                       "views": {view: _decision(logits[token, view], ctx["targets"])
                                 for view in VIEWS if (token, view) in logits}})
    return result


def _decision(logits, targets):
    order = np.argsort(-logits, kind="stable")
    margin = float(logits[order[0]] - logits[order[1]])
    if not math.isfinite(margin) or margin < 0:
        raise h.NasoFieldError("Nonfinite decision margin")
    return str(targets[order[0]]), margin


def _accepted(decision, threshold):
    label, margin = decision
    return margin > 0 and margin >= threshold


def _calibrate(rows, targets):
    """Grid scan all validation margins; no model fitting; O(n log n)."""
    ids = [str(i) for i in targets]
    totals = Counter(row["bucket"] for row in rows)
    if any(totals[k] == 0 for k in (*ids, *CONTROL_BUCKETS)):
        raise h.NasoFieldError("Calibration missing target or control bucket")
    candidates = defaultdict(list)
    for row in rows:
        label, margin = row["views"]["full_frame"]
        if margin > 0:
            candidates[margin].append((row["bucket"], label))
    accepted, correct = Counter(), Counter()
    best = None
    n = sum(totals[k] for k in ids)
    for threshold in sorted(candidates, reverse=True):
        for bucket, label in candidates[threshold]:
            accepted[bucket] += 1
            correct[bucket] += int(bucket == label)
        coverage = sum(accepted[k] for k in ids) / n
        global_top1 = sum(correct[k] for k in ids) / n
        macro = sum(correct[k] / totals[k] for k in ids) / len(ids)
        negative = {k: accepted[k] / totals[k] for k in CONTROL_BUCKETS}
        if (coverage < EVAL_SPEC["minimum_target_coverage"]
                or global_top1 < EVAL_SPEC["minimum_global_top1"]
                or macro < EVAL_SPEC["minimum_macro_top1"]
                or max(negative.values()) > EVAL_SPEC["maximum_each_negative_acceptance"]):
            continue
        key = (macro, global_top1, -max(negative.values()), threshold)
        if best is None or key > best[0]:
            best = key, {"threshold": threshold, "target_coverage": coverage,
                         "global_top1": global_top1, "macro_top1": macro,
                         "negative_acceptance": negative,
                         "counts": {k: {"total": totals[k], "accepted": accepted[k],
                                        "correct": correct[k] if k in ids else None}
                                    for k in (*ids, *CONTROL_BUCKETS)}}
    return None if best is None else best[1]


def _calibration_payload(ctx, app, rows, approval_sha256):
    selection = _calibrate(rows, ctx["targets"])
    return {"schema": CAL_SCHEMA, "status": "calibration_candidate" if selection else "calibration_blocked",
            "head_sha256": ctx["head_sha256"], "receipt_sha256": ctx["receipt_sha256"],
            "review_sha256": ctx["review_sha256"], "approval_sha256": approval_sha256,
            "validation_feature_sha256": app["feature_sha256"],
            "evaluation_spec": EVAL_SPEC, "selection": selection,
            "validation_representatives": len(rows),
            "scientific_validation": False, "release_authorized": False}


def calibrate(*, approval, approval_sha256, approval_evidence, features, **common):
    ctx = _context(**common)
    app = _approval(approval, approval_sha256, approval_evidence, "validation", ctx)
    rows = _heldout(_pinned(features, app["feature_sha256"], fit.MAX_FEATURES,
                            "validation features"), "validation", ctx)
    return _calibration_payload(ctx, app, rows, approval_sha256)


def _frozen_calibration(path, sha256, ctx):
    data = _pinned(path, sha256, MAX_ARTIFACT, "frozen calibration")
    cal = h._json(data, "frozen calibration")
    fit._keys(cal, ("schema", "status", "head_sha256", "receipt_sha256", "review_sha256",
                    "approval_sha256", "validation_feature_sha256", "evaluation_spec",
                    "selection", "validation_representatives", "scientific_validation", "release_authorized"), "calibration")
    expected = {"schema": CAL_SCHEMA, "status": "calibration_candidate",
                "head_sha256": ctx["head_sha256"], "receipt_sha256": ctx["receipt_sha256"],
                "review_sha256": ctx["review_sha256"], "evaluation_spec": EVAL_SPEC,
                "scientific_validation": False, "release_authorized": False}
    fit._check_equal({k: cal[k] for k in expected}, expected, "frozen calibration")
    if not h._sha(cal["approval_sha256"]) or not h._sha(cal["validation_feature_sha256"]):
        raise h.NasoFieldError("Calibration provenance absent")
    s = cal["selection"]
    fit._keys(s, ("threshold", "target_coverage", "global_top1", "macro_top1",
                  "negative_acceptance", "counts"), "calibration selection")
    fit._keys(s["negative_acceptance"], CONTROL_BUCKETS, "negative acceptance")
    for value in (s["target_coverage"], s["global_top1"], s["macro_top1"],
                  *s["negative_acceptance"].values()):
        if type(value) not in (int, float) or not 0 <= value <= 1:
            raise h.NasoFieldError("Invalid calibration aggregate")
    ids = tuple(map(str, ctx["targets"]))
    counts = s["counts"]
    fit._keys(counts, (*ids, *CONTROL_BUCKETS), "calibration counts")
    for k, cell in counts.items():
        fit._keys(cell, ("total", "accepted", "correct"), "calibration count cell")
        d, a, c = cell["total"], cell["accepted"], cell["correct"]
        if type(d) is not int or type(a) is not int or not 0 <= a <= d <= fit.MAX_ROWS or d == 0:
            raise h.NasoFieldError("Invalid calibration counts")
        if (k in ids and (type(c) is not int or not 0 <= c <= a)) or (k not in ids and c is not None):
            raise h.NasoFieldError("Invalid calibration correct counts")
    d = sum(counts[k]["total"] for k in ids)
    fit._check_equal({"target_coverage": s["target_coverage"], "global_top1": s["global_top1"],
                      "macro_top1": s["macro_top1"], "negative_acceptance": s["negative_acceptance"],
                      "validation_representatives": cal["validation_representatives"]},
                     {"target_coverage": sum(counts[k]["accepted"] for k in ids)/d,
                      "global_top1": sum(counts[k]["correct"] for k in ids)/d,
                      "macro_top1": sum(counts[k]["correct"]/counts[k]["total"] for k in ids)/len(ids),
                      "negative_acceptance": {k: counts[k]["accepted"]/counts[k]["total"] for k in CONTROL_BUCKETS},
                      "validation_representatives": sum(c["total"] for c in counts.values())},
                     "calibration count consistency")
    # Counts must also match the independently reviewed representative cohort.
    validation_counts = Counter(_row_bucket(ctx["rows"][token]) for token in ctx["primary"]
                                if ctx["rows"][token]["split"] == "validation")
    if any(counts[k]["total"] != validation_counts[k] for k in counts):
        raise h.NasoFieldError("Calibration denominators differ from reviewed validation cohort")
    t = s["threshold"]
    if (type(t) not in (int, float) or not math.isfinite(t) or t <= 0
            or min(s["target_coverage"], s["global_top1"], s["macro_top1"]) < 0.8
            or max(s["negative_acceptance"].values()) > 0.1):
        raise h.NasoFieldError("Frozen calibration is not feasible")
    return cal


def _wilson(n, d):
    if not d:
        return None
    z = 1.959963984540054
    p = n / d
    den = 1 + z*z/d
    mid = (p + z*z/(2*d))/den
    half = z*math.sqrt(p*(1-p)/d + z*z/(4*d*d))/den
    return [max(0., mid-half), min(1., mid+half)]


def _test_report(rows, targets, threshold, audit):
    """Aggregate per-capture primary events; resample the same components."""
    ids = [str(t) for t in targets]
    # Matrices contain component sufficient statistics, never published.
    groups = sorted({r["component"] for r in rows})
    gindex = {g: i for i, g in enumerate(groups)}
    stats = defaultdict(lambda: np.zeros((len(groups), 2), dtype=np.int64))
    confusion = {k: Counter() for k in ids}
    shared = ({r["site"] for r in rows if r["bucket"] == str(LITURATUS)}
              & {r["site"] for r in rows if r["bucket"] == "unseen_elegans"})
    def add(key, r, ok):
        stats[key][gindex[r["component"]]] += (int(ok), 1)
    for r in rows:
        k = r["bucket"]
        pred, _ = r["views"]["full_frame"]
        accepted = _accepted(r["views"]["full_frame"], threshold)
        if k in ids:
            add("global_top1", r, pred == k and accepted)
            add("coverage", r, accepted)
            if accepted:
                add("selective_accuracy", r, pred == k)
            add("class:"+k, r, pred == k and accepted)
            confusion[k][pred if accepted else "abstain"] += 1
        else:
            add("negative:"+k, r, accepted)
            if k == "unseen_elegans" and r["site"] in shared and str(LITURATUS) in ids:
                add("shared_elegans_to_lituratus", r, accepted and pred == str(LITURATUS))
        if k != "nonfish":
            for view in VIEWS:
                decision = r["views"][view]
                selected = _accepted(decision, threshold)
                if k in ids:
                    add("closed:"+view+":"+k, r, decision[0] == k)
                    add("open:"+view+":"+k, r, decision[0] == k and selected)
                else:
                    add("paired_negative:"+view+":"+k, r, selected)
    # Stable reporting keys even if a selective or shared-site cell is empty.
    stats["selective_accuracy"]
    stats["shared_elegans_to_lituratus"]
    keys = sorted(stats)
    cube = np.stack([stats[k] for k in keys], axis=1)
    totals = cube.sum(axis=0)
    def rates(array):
        with np.errstate(invalid="ignore", divide="ignore"):
            values = array[:,0] / array[:,1]
        by = dict(zip(keys, values))
        by["macro_top1"] = np.mean([by["class:"+k] for k in ids])
        for mode in ("closed", "open"):
            for view in VIEWS:
                by[mode+":"+view] = np.mean([by[mode+":"+view+":"+k] for k in ids])
            by[mode+":full_minus_fish"] = by[mode+":full_frame"] - by[mode+":fish_only"]
            by[mode+":full_minus_background"] = by[mode+":full_frame"] - by[mode+":background_only"]
        return by
    point = rates(totals)
    samples = {k: [] for k in point}
    rng = np.random.default_rng(EVAL_SPEC["bootstrap_seed"])
    reps = EVAL_SPEC["bootstrap_replicates"]
    for _ in range(reps):
        weights = np.bincount(rng.integers(len(groups), size=len(groups)), minlength=len(groups))
        values = rates(np.einsum("g,gkd->kd", weights, cube))
        for key, v in values.items():
            if np.isfinite(v):
                samples[key].append(float(v))
    # Guard insufficient component support for every proportion, and joint
    # support for every macro/difference (not just global component count).
    counts = {key: int(np.count_nonzero(stats[key][:,1])) for key in keys}
    def component_support(key):
        if key in counts:
            return counts[key]
        if key == "macro_top1":
            return min(counts["class:"+k] for k in ids)
        mode = key.split(":")[0]
        return min(counts[mode+":"+v+":"+k] for v in VIEWS for k in ids)
    metrics = {}
    for key, value in point.items():
        invalid = reps - len(samples[key])
        support = component_support(key)
        interval = None
        reason = None
        if support < 5:
            reason = "insufficient_declared_components"
        elif invalid > reps * EVAL_SPEC["maximum_invalid_fraction"]:
            reason = "too_many_invalid_bootstrap_replicates"
        else:
            interval = np.percentile(samples[key], [2.5, 97.5]).tolist()
        item = {"value": float(value) if np.isfinite(value) else None,
                "component_bootstrap_95": interval, "bootstrap_invalid_replicates": invalid,
                "bootstrap_unavailable_reason": reason, "declared_components": support}
        if key in stats:
            n, d = map(int, totals[keys.index(key)])
            item.update(numerator=n, denominator=d, wilson_95_descriptive=_wilson(n,d))
        metrics[key] = item
    macro_full, macro_fish, macro_bg = [point["closed:"+v] for v in VIEWS]
    context_flags = {"fish_drop_gt_10pp": bool(macro_full-macro_fish > .10),
                     "background_gt_chance_plus_10pp": bool(macro_bg > 1/len(ids)+.10),
                     "full_minus_background_le_20pp": bool(macro_full-macro_bg <= .20)}
    criteria = {"global_top1_ge_80": bool(point["global_top1"] >= .8),
                "macro_top1_ge_80": bool(point["macro_top1"] >= .8),
                "coverage_ge_80": bool(point["coverage"] >= .8),
                "each_negative_acceptance_le_10": {k: bool(point["negative:"+k] <= .1) for k in CONTROL_BUCKETS}}
    def lower_at_least(key, interval, limit):
        bounds = metrics[key][interval]
        return None if bounds is None else bounds[0] >= limit
    def upper_at_most(key, interval, limit):
        bounds = metrics[key][interval]
        return None if bounds is None else bounds[1] <= limit
    interval_criteria = {
        "global_top1_wilson_lower_ge_80_descriptive": lower_at_least("global_top1","wilson_95_descriptive",.8),
        "global_top1_component_bootstrap_lower_ge_80": lower_at_least("global_top1","component_bootstrap_95",.8),
        "macro_top1_component_bootstrap_lower_ge_80": lower_at_least("macro_top1","component_bootstrap_95",.8),
        "each_negative_wilson_upper_le_10_descriptive": {k: upper_at_most("negative:"+k,"wilson_95_descriptive",.1)
                                                       for k in CONTROL_BUCKETS}}
    return {"status": "test_evaluated_unvalidated", "scientific_validation": False,
            "release_authorized": False, "controlled_transfer_validated": False,
            "anatomy_robustness_validated": False,
            "threshold_probability_calibrated": False,
            "scientific_accuracy_measured": False,
            "numerical_heldout_metrics_computed": True,
            "threshold": threshold, "target_aphia_ids": list(targets),
            "test_representatives": len(rows), "declared_components": len(groups),
            "metrics": metrics, "confusion_counts": {k: dict(sorted(v.items())) for k,v in confusion.items()},
            "paired_context_flags_closed_macro": context_flags,
            "point_criteria_observed": criteria, "interval_criteria_observed": interval_criteria,
            "shared_site_metadata_support": audit["shared_site_challenges"],
            "limitation": "Numerical estimates under declared groups; external scientific review and release are separate."}


def _closed_baseline_rule(train_labels, targets):
    """Freeze the majority reference using reviewed TRAIN targets only."""
    counts = Counter(train_labels)
    if (len(targets) < 2 or len(set(targets)) != len(targets)
            or any(type(k) is not int or k <= 0 for k in targets)
            or set(counts) != set(targets)):
        raise h.NasoFieldError("Closed baseline training target coverage differs from registration")
    majority = min(targets, key=lambda k: (-counts[k], k))
    return majority, {str(k): counts[k] for k in sorted(targets)}


def _closed_baseline_report(rule, rows, targets):
    """Aggregate the same test captures, with no use of decisions or margins.

    Called only after the existing test gate and exact heldout row validation.
    The uniform reference is analytical expectation, not sampled predictions.
    """
    majority, training_counts = rule
    ids = tuple(map(str, targets))
    totals = Counter(row["bucket"] for row in rows)
    if set(totals) != set(ids) | set(CONTROL_BUCKETS):
        raise h.NasoFieldError("Closed baseline missing target/control test bucket")
    n = sum(totals[k] for k in ids)
    chance = 1 / len(ids)
    predicted = str(majority)

    def rate(num, den):
        return {"numerator": num, "denominator": den, "value": num / den}

    # These deliberately naive closed-set references always select a target,
    # so both accept every control and every target (including events on
    # which the fitted head abstains). They have no learned rejection rule.
    per_class = {k: rate(totals[k] if k == predicted else 0, totals[k]) for k in ids}
    return {
        "schema": "finder-naso-field-closed-baselines-v1",
        "status": "diagnostic_only_unvalidated",
        "training_basis": "reviewed_training_target_primary_captures_only",
        "training_target_counts": training_counts,
        "test_basis": "same_reviewed_primary_captures_as_head_full_frame",
        "test_target_count": n,
        "test_representative_count": len(rows),
        "target_class_count": len(ids),
        "acceptance_policy": "always_accept_all_targets_and_controls",
        "target_coverage": rate(n, n),
        "target_abstentions": 0,
        "negative_false_acceptance": {k: rate(totals[k], totals[k]) for k in CONTROL_BUCKETS},
        "majority": {
            "prediction_aphia_id": majority,
            "tie_break": "lowest_numeric_aphia_id",
            "global_top1": rate(totals[predicted], n),
            "macro_top1": {"value": sum(v["value"] for v in per_class.values()) / len(ids),
                           "target_class_count": len(ids)},
            "per_target_top1": per_class,
        },
        "uniform": {
            "kind": "analytical_expectation_not_empirical",
            "expected_global_top1": chance,
            "expected_macro_top1": chance,
            "expected_per_target_top1": {k: chance for k in ids},
            "random_predictions_generated": False,
        },
        "diagnostic_only": True,
        "scientific_validation": False,
        "release_authorized": False,
        "limitations": [
            "Closed-set references always accept; the false acceptance rates are diagnostic, not threshold criteria.",
            "The uniform values are mathematical expectations, not outcomes of random predictions.",
            "Do not use this report to select targets, thresholds, or partitions; shape/pigment descriptor baseline remains unvalidated.",
        ],
    }


def evaluate(*, approval, approval_sha256, approval_evidence, features,
             calibration, calibration_sha256, **common):
    ctx = _context(**common)
    # The majority rule is fixed from reviewed TRAIN representatives before
    # opening any test features; never use it to select a calibration.
    baseline_rule = _closed_baseline_rule(ctx["train_labels"], ctx["targets"])
    # Freeze verified calibration and stage approval *before opening test
    # features*. Do not use validation feature input or select any threshold.
    cal = _frozen_calibration(calibration, calibration_sha256, ctx)
    app = _approval(approval, approval_sha256, approval_evidence, "test", ctx, calibration_sha256)
    if app["feature_sha256"] == cal["validation_feature_sha256"]:
        raise h.NasoFieldError("Test feature artifact equals validation feature artifact")
    rows = _heldout(_pinned(features, app["feature_sha256"], fit.MAX_FEATURES,
                            "test features"), "test", ctx)
    result = _test_report(rows, ctx["targets"], cal["selection"]["threshold"], ctx["audit"])
    result["evaluation_spec"] = EVAL_SPEC
    result["closed_set_baselines"] = _closed_baseline_report(baseline_rule, rows, ctx["targets"])
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="stage", required=True)
    for stage in ("calibrate", "test"):
        p = sub.add_parser(stage)
        for key in ("plan", "rationale", "manifest", "review", "evidence", "train-features",
                    "head", "receipt", "approval", "approval-evidence", "features", "private-output"):
            p.add_argument("--"+key, type=Path, required=True)
        for key in ("review-sha256", "receipt-sha256", "approval-sha256"):
            p.add_argument("--"+key, required=True)
        if stage == "test":
            p.add_argument("--calibration", type=Path, required=True)
            p.add_argument("--calibration-sha256", required=True)
    args = vars(parser.parse_args(argv))
    stage = args.pop("stage")
    output = args.pop("private_output")
    try:
        # Output must be a new private file, never an auto-published report.
        if output.exists():
            raise h.NasoFieldError("Private output exists")
        result = (calibrate if stage == "calibrate" else evaluate)(**args)
        encoded = (h._canonical(result)+"\n").encode()
        with os.fdopen(os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
            stream.write(encoded)
    except (OSError, ValueError, RecursionError, OverflowError):
        parser.exit(2, "Naso F1 evaluation blocked: invalid input, pin, review, support, approval or output.\n")
    print(json.dumps({"status": result["status"], "scientific_validation": False,
                      "release_authorized": False}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
