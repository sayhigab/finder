"""Offline prospective binary genus-rank embedding reference benchmark; not a release gate."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
import os
from pathlib import Path
import sys
import numpy as np
from . import naso_field_head as h
from . import naso_field_views as v

LABELS = ("stegastes", "other_pomacentridae")
GROUPS = ("observer", "site", "credit", "event", "asset_group", "cohort")
DIGESTS = ("asset", "image_sha256", "embedding_sha256")
STAGES = ("development", "validation", "test")
SPEC = {
    "schema": "finder-stegastes-reference-protocol-v1",
    "rank": "genus_binary_within_pomacentridae",
    "encoder": {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                "weights_sha256": h.BACKBONE_SHA256, "preprocess": h.PREPROCESS,
                "dimension": h.FEATURES, "representation": "final_cls"},
    "representative": "min_asset_hmac_per_event_proxy_and_label",
    "gallery_per_label": 20, "calibration_min_events_per_label": 10,
    "test_min_events_per_label": 20, "test_min_components_per_label": 5,
    "test_min_observers_per_label": 5, "test_min_sites_per_label": 2,
    "test_country": "BR", "test_not_before": "2024-01-01",
    "development_not_after": "2023-12-31",
    "score": "max_cosine_per_label", "top1": "largest_class_max",
    "margin": "top_class_max_minus_other_class_max",
    "decision": "abstain_on_tie_or_margin_below_threshold",
    "calibration_grid": "positive_observed_validation_margins_plus_all_abstain",
    "selection": "max_macro_recall_then_highest_threshold",
    "baseline": "positive_margin_top1_without_calibrated_threshold",
}
PREFIX = "finder-stegastes-reference-"
MAX_MANIFEST = 8 * 1024 * 1024
MAX_FEATURES = 64 * 1024 * 1024
MAX_ROWS = 4096


def fail(message):
    raise h.NasoFieldError(message)


def keys(obj, expected):
    if not isinstance(obj, dict) or set(obj) != set(expected):
        fail("Unexpected private schema fields")


def exact(actual, expected):
    if h._canonical(actual) != h._canonical(expected):
        fail("Private protocol or binding mismatch")


def pin_read(fd, filename, pin, maximum=MAX_MANIFEST):
    raw = v._private_read(fd, filename, maximum, "reference artifact")
    v._pin(raw, pin, "reference artifact")
    return raw


def text(value):
    return isinstance(value, str) and 0 < len(value) <= 255 and value == value.strip() and value.isprintable()


def parsed_date(value):
    if not isinstance(value, str):
        fail("Invalid date")
    d = date.fromisoformat(value)
    if d.isoformat() != value or d > date.today():
        fail("Invalid collection date")
    return d


def read_manifest(raw, stage):
    obj = h._json(raw, "reference manifest")
    keys(obj, ("schema", "stage", "protocol", "group_domain", "rows",
               "independently_reviewed", "before_scores", "groups_complete",
               "licenses_checked", "labels_reviewed", "external_collection"))
    exact(obj["schema"], PREFIX + "manifest-v1")
    exact(obj["stage"], stage)
    exact(obj["protocol"], SPEC)
    if (not h._sha(obj["group_domain"])
            or any(obj[k] is not True for k in ("independently_reviewed", "before_scores",
                                                 "groups_complete", "licenses_checked", "labels_reviewed"))
            or obj["external_collection"] is not (stage == "test")
            or not isinstance(obj["rows"], list) or not 1 <= len(obj["rows"]) <= MAX_ROWS):
        fail("Incomplete independent manifest declarations")
    seen = {k: set() for k in DIGESTS}
    focal_events = {}
    for row in obj["rows"]:
        keys(row, ("label", "source", "date", "country", *DIGESTS, *GROUPS))
        if (row["label"] not in LABELS or not text(row["source"])
                or not isinstance(row["country"], str) or len(row["country"]) != 2
                or not row["country"].isascii() or not row["country"].isalpha()
                or not row["country"].isupper()
                or not all(h._sha(row[k]) for k in (*DIGESTS, *GROUPS))):
            fail("Invalid reference manifest row")
        d = parsed_date(row["date"])
        if stage == "test" and (row["country"] != SPEC["test_country"]
                               or d < date.fromisoformat(SPEC["test_not_before"])):
            fail("External test outside recent Brazil scope")
        if stage != "test" and d > date.fromisoformat(SPEC["development_not_after"]):
            fail("Development and calibration must be historical")
        focal = row["asset_group"]
        identity = row["event"], row["label"]
        if focal in focal_events and focal_events[focal] != identity:
            fail("Focal asset group crosses events or has inconsistent labels")
        focal_events[focal] = identity
        for k in DIGESTS:
            if row[k] in seen[k]:
                fail("Duplicate asset, image or embedding")
            seen[k].add(row[k])
    return obj


def disjoint(*manifests):
    if len({obj["group_domain"] for obj in manifests}) != 1:
        fail("Group HMAC domain must be common across partitions")
    seen = set()
    for obj in manifests:
        # Conservative: identical opaque tokens prohibited across partitions,
        # including across columns. No raw identifiers or HMAC secret needed.
        items = {row[k] for row in obj["rows"] for k in (*DIGESTS, *GROUPS)}
        if seen & items:
            fail("Cross-partition group or digest overlap")
        seen |= items


def components(obj):
    rows = obj["rows"]
    parent = list(range(len(rows)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    known = {}
    for i, row in enumerate(rows):
        for k in GROUPS:
            token = row[k]
            if token in known:
                parent[find(i)] = find(known[token])
            else:
                known[token] = i
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    return list(groups.values())


def representatives(obj, stage):
    comps = components(obj)
    by_event = defaultdict(list)
    for row in obj["rows"]:
        by_event[row["event"]].append(row)

    reps = {label: [] for label in LABELS}
    for event_rows in by_event.values():
        for label in LABELS:
            matching = [r for r in event_rows if r["label"] == label]
            if matching:
                reps[label].append(min(matching, key=lambda r: r["asset"]))
    minimum = SPEC["gallery_per_label"] if stage == "development" else SPEC[
        "calibration_min_events_per_label" if stage == "validation" else "test_min_events_per_label"]
    if any(len(rows) < minimum for rows in reps.values()):
        fail("Insufficient distinct event proxies by label")
    selected = []
    for label in LABELS:
        ordered = sorted(reps[label], key=lambda r: r["asset"])
        selected.extend(ordered[:minimum] if stage == "development" else ordered)
    selected_tokens = {r["asset"] for r in selected}
    selected_groups = [[r for r in group if r["asset"] in selected_tokens] for group in comps]
    selected_groups = [g for g in selected_groups if g]
    mixed = lambda groups: sum(len({r["label"] for r in group}) > 1 for group in groups)
    events_by_label = {k: len(x) for k, x in reps.items()}
    components_by_label = {
        k: sum(any(r["label"] == k for r in g) for g in comps) for k in LABELS}
    selected_components_by_label = {
        k: sum(any(r["label"] == k for r in g) for g in selected_groups) for k in LABELS}
    selected_observers_by_label = {
        k: len({r["observer"] for r in selected if r["label"] == k}) for k in LABELS}
    selected_sites_by_label = {
        k: len({r["site"] for r in selected if r["label"] == k}) for k in LABELS}
    if stage == "test" and any(
        selected_components_by_label[k] < SPEC["test_min_components_per_label"]
        or selected_observers_by_label[k] < SPEC["test_min_observers_per_label"]
        or selected_sites_by_label[k] < SPEC["test_min_sites_per_label"] for k in LABELS):
        fail("Insufficient external test component, observer or site diversity")
    selected_events = defaultdict(list)
    for row in selected:
        selected_events[row["event"]].append(row)
    return selected, {
        "assets": len(obj["rows"]), "events": len(by_event), "components": len(comps),
        "mixed_label_events": mixed(by_event.values()), "mixed_label_components": mixed(comps),
        "selected_events": len(selected_events),
        "selected_mixed_label_events": mixed(selected_events.values()),
        "selected_components": len(selected_groups),
        "selected_mixed_label_components": mixed(selected_groups),
        "distinct_groups": {k: len({r[k] for r in obj["rows"]}) for k in GROUPS},
        "distinct_sources": len({r["source"] for r in obj["rows"]}),
        "events_by_label": events_by_label,
        "components_by_label": components_by_label,
        "selected_components_by_label": selected_components_by_label,
        "selected_observers_by_label": selected_observers_by_label,
        "selected_sites_by_label": selected_sites_by_label,
        "representatives_by_label": dict(Counter(r["label"] for r in selected)),
    }


def read_features(raw, obj, manifest_pin):
    payload = h._json(raw, "reference features")
    keys(payload, ("schema", "manifest_sha256", "encoder", "rows"))
    exact(payload["schema"], PREFIX + "features-v1")
    exact(payload["manifest_sha256"], manifest_pin)
    exact(payload["encoder"], SPEC["encoder"])
    expected = {r["asset"]: r for r in obj["rows"]}
    values = {}
    if not isinstance(payload["rows"], list) or len(payload["rows"]) != len(expected):
        fail("Incomplete reviewed embedding coverage")
    for record in payload["rows"]:
        keys(record, ("asset", "image_sha256", "vector"))
        token = record["asset"]
        if not h._sha(token) or token not in expected or token in values:
            fail("Unknown or duplicate feature asset")
        row = expected[token]
        exact(record["image_sha256"], row["image_sha256"])
        vector = h._array(record["vector"], (h.FEATURES,))
        # Pin canonical JSON values plus the complete feature file. The digest
        # is representation-specific (not a near-duplicate detector).
        exact(h._digest(h._canonical(record["vector"]).encode("utf-8")), row["embedding_sha256"])
        norm = np.linalg.norm(vector)
        if not np.isfinite(norm) or norm <= 0:
            fail("Invalid cosine vector")
        values[token] = vector / norm
    return values


def scores(rows, values, gallery_rows, gallery_values):
    arrays = {label: np.stack([gallery_values[r["asset"]] for r in gallery_rows if r["label"] == label])
              for label in LABELS}
    result = []
    for row in rows:
        raw = [float(np.clip((arrays[label] @ values[row["asset"]]).max(), -1, 1)) for label in LABELS]
        winner = LABELS[0 if raw[0] >= raw[1] else 1]
        result.append((row["label"], winner, abs(raw[0] - raw[1])))
    return result


def metrics(scored, threshold):
    n, hits, accepted = Counter(), Counter(), Counter()
    for actual, winner, margin in scored:
        n[actual] += 1
        if threshold is not None and margin > 0 and margin >= threshold:
            accepted[actual] += 1
            hits[actual] += int(actual == winner)
    recall = {k: hits[k] / n[k] for k in LABELS}
    total = sum(n.values())
    return {"n_event_label_representatives": total, "n_by_label": dict(n),
            "correct_by_label": {k: hits[k] for k in LABELS},
            "accepted_by_label": {k: accepted[k] for k in LABELS},
            "abstained_by_label": {k: n[k] - accepted[k] for k in LABELS},
            "recall_by_label": recall, "macro_recall": sum(recall.values()) / 2,
            "micro_recall": sum(hits.values()) / total,
            "coverage": sum(accepted.values()) / total,
            "coverage_by_label": {k: accepted[k] / n[k] for k in LABELS}}


def calibrate(scored):
    # Abstentions are errors. Tie-break: strictest threshold of equal macro
    # recall; None (all abstain) if no candidate improves on all abstain.
    candidates = sorted({m for _, _, m in scored if m > 0}, reverse=True)
    best, result = None, metrics(scored, None)
    for threshold in candidates:
        report = metrics(scored, threshold)
        if report["macro_recall"] > result["macro_recall"]:
            best, result = threshold, report
    return best, result


def approve(fd, args, stage, prior):
    raw = pin_read(fd, args.approval, args.approval_sha256)
    app = h._json(raw, "reference approval")
    keys(app, ("schema", "stage", "protocol", "manifest_sha256", "features_sha256",
               "evidence_sha256", "previous", "approval_effective",
               "independent_review", "partition_not_used_for_selection"))
    exact({k: app[k] for k in ("schema", "stage", "protocol", "previous", "approval_effective",
                                "independent_review", "partition_not_used_for_selection")},
          {"schema": PREFIX + "approval-v1", "stage": stage, "protocol": SPEC, "previous": prior,
           "approval_effective": True, "independent_review": True, "partition_not_used_for_selection": True})
    for k in ("manifest_sha256", "features_sha256", "evidence_sha256"):
        if not h._sha(app[k]):
            fail("Missing independent artifact pin")
    pin_read(fd, args.evidence, app["evidence_sha256"])
    return app


def write_receipt(fd, name, payload):
    raw = (h._canonical(payload) + "\n").encode("utf-8")
    filefd = os.open(v._name(name), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                     0o600, dir_fd=fd)
    with os.fdopen(filefd, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    return h._digest(raw)


def stage_inputs(fd, args, stage, prior, previous_manifests):
    app = approve(fd, args, stage, prior)
    manifest = read_manifest(pin_read(fd, args.manifest, app["manifest_sha256"]), stage)
    disjoint(*previous_manifests, manifest)
    selected, support = representatives(manifest, stage)
    # Approvals, manifests, cross-split and support checks precede feature access.
    features = read_features(pin_read(fd, args.features, app["features_sha256"], MAX_FEATURES),
                             manifest, app["manifest_sha256"])
    return app, manifest, selected, support, features


def selection_pin(selected):
    return h._digest(h._canonical([r["asset"] for r in selected]).encode("utf-8"))


def gallery_context(fd, args):
    receipt = h._json(pin_read(fd, args.gallery, args.gallery_sha256), "gallery receipt")
    keys(receipt, ("schema", "protocol", "manifest_sha256", "features_sha256",
                   "approval_sha256", "selection_sha256"))
    exact(receipt["schema"], PREFIX + "gallery-v1")
    exact(receipt["protocol"], SPEC)
    manifest = read_manifest(pin_read(fd, args.gallery_manifest, receipt["manifest_sha256"]), "development")
    selected, support = representatives(manifest, "development")
    exact(receipt["selection_sha256"], selection_pin(selected))
    features = read_features(pin_read(fd, args.gallery_features, receipt["features_sha256"], MAX_FEATURES),
                             manifest, receipt["manifest_sha256"])
    return manifest, selected, features, support


def run(args):
    filenames = [value for key, value in vars(args).items() if key not in ("stage", "private_root")
                 and not key.endswith("_sha256")]
    if len(set(filenames)) != len(filenames):
        fail("Artifact paths must be distinct")
    with v._root_fd(args.private_root) as fd:
        for filename in filenames:
            v._name(filename)
        if args.stage != "test" and v._exists_at(fd, args.output):
            fail("Private receipt already exists")
        if args.stage == "development":
            app, _, selected, support, _ = stage_inputs(fd, args, args.stage, {}, [])
            receipt = {"schema": PREFIX + "gallery-v1", "protocol": SPEC,
                       "manifest_sha256": app["manifest_sha256"], "features_sha256": app["features_sha256"],
                       "approval_sha256": args.approval_sha256, "selection_sha256": selection_pin(selected)}
            return {"gallery_receipt_sha256": write_receipt(fd, args.output, receipt), "support": support}
        gallery, selected, gallery_values, gallery_support = gallery_context(fd, args)
        prior = {"gallery_sha256": args.gallery_sha256}
        previous = [gallery]
        if args.stage == "test":
            cal = h._json(pin_read(fd, args.calibration, args.calibration_sha256), "calibration receipt")
            keys(cal, ("schema", "protocol", "gallery_sha256", "manifest_sha256", "features_sha256",
                       "approval_sha256", "threshold"))
            exact(cal["schema"], PREFIX + "calibration-v1")
            exact(cal["protocol"], SPEC)
            exact(cal["gallery_sha256"], args.gallery_sha256)
            threshold = cal["threshold"]
            if threshold is not None and (type(threshold) not in (float, int) or not 0 < threshold <= 2):
                fail("Invalid frozen threshold")
            previous.append(read_manifest(pin_read(fd, args.calibration_manifest, cal["manifest_sha256"]),
                                          "validation"))
            disjoint(*previous)
            representatives(previous[1], "validation")
            prior["calibration_sha256"] = args.calibration_sha256
        app, manifest, query, support, values = stage_inputs(fd, args, args.stage, prior, previous)
        scored = scores(query, values, selected, gallery_values)
        if args.stage == "validation":
            threshold, report = calibrate(scored)
            receipt = {"schema": PREFIX + "calibration-v1", "protocol": SPEC, **prior,
                       "manifest_sha256": app["manifest_sha256"], "features_sha256": app["features_sha256"],
                       "approval_sha256": args.approval_sha256, "threshold": threshold}
            return {"calibration_receipt_sha256": write_receipt(fd, args.output, receipt),
                    "support": support, "gallery_support": gallery_support, "threshold": threshold,
                    "metrics": report, "uncalibrated_top1": metrics(scored, 0)}
        return {"support": support, "gallery_support": gallery_support,
                "threshold": threshold, "metrics": metrics(scored, threshold),
                "uncalibrated_top1": metrics(scored, 0)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="stage", required=True)
    for stage in STAGES:
        s = sub.add_parser(stage)
        s.add_argument("--private-root", type=Path, required=True)
        fields = ["approval", "approval-sha256", "evidence", "manifest", "features"]
        if stage != "test":
            fields.append("output")
        if stage != "development":
            fields += ["gallery", "gallery-sha256", "gallery-manifest", "gallery-features"]
        if stage == "test":
            fields += ["calibration", "calibration-sha256", "calibration-manifest"]
        for field in fields:
            s.add_argument("--" + field, required=True)
    args = p.parse_args(argv)
    try:
        result = run(args)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError):
        print("Reference benchmark blocked: private paths, pins, declarations, support or leakage.", file=sys.stderr)
        return 2
    print(json.dumps({"schema": PREFIX + "aggregate-v1", "stage": args.stage, **result,
                      "scope": "binary_genus_within_pomacentridae_only",
                      "weights_adjusted": False, "model_eligible": False, "confidence": None,
                      "scientific_validation": False, "independence_certified": False,
                      "review_status": "externally_declared_not_authenticated",
                      "caveats": ["not species identification or open-set rejection",
                                  "one representative per event proxy and label; events in a transitive component are dependent",
                                  "event proxies are not verified captures; declared groups, labels, encoder and review provenance not independently authenticated"]},
                     indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
