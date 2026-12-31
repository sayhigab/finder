"""Offline two-reader preview triage; no original acquisition or model inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s

SCHEMA = "finder-source-photo-preview-gate-v1"
SCHEMA_V2 = "finder-source-photo-preview-gate-v2"
SELECTION = "finder-source-photo-preview-selection-v1"
SELECTION_V2 = "finder-source-photo-preview-selection-v2"
MAX_ROWS = 512
MAX_JSON = 2 * 1024 * 1024
RULE = s.RULE
ENVIRONMENT = ("natural_underwater", "controlled", "emersed_uncontrolled", "unknown")
CONDITION = ("apparently_intact", "deteriorated_or_remains", "unknown")
HANDLING = ("none_observed", "held_or_handled", "unknown")


def manifest(raw):
    obj = h._json(raw, "preview gate manifest")
    r.keys(obj, ("schema", "usage", "rows"))
    if (obj["schema"] not in (SCHEMA, SCHEMA_V2) or obj["usage"] != r.USAGE
            or not isinstance(obj["rows"], list) or not 1 <= len(obj["rows"]) <= MAX_ROWS):
        r.fail("Invalid bounded development preview manifest")
    seen = [set(), set(), set()]
    for row in obj["rows"]:
        r.keys(row, ("record_id", "preview_file", "preview_sha256", "preview_bytes", "reviews"))
        keys = (v._name(row["record_id"]), v._name(row["preview_file"]), row["preview_sha256"])
        if (not h._sha(keys[2]) or type(row["preview_bytes"]) is not int
                or not 0 < row["preview_bytes"] <= h.MAX_IMAGE_BYTES):
            r.fail("Invalid preview identity or byte bound")
        for key, group in zip(keys, seen):
            if key in group:
                r.fail("Duplicate preview identity")
            group.add(key)
        if not isinstance(row["reviews"], list) or len(row["reviews"]) != 2:
            r.fail("Exactly two preview reviews required")
        for review in row["reviews"]:
            base = ("reviewer", "focal", "pose", "box", "visible_label_or_marker")
            r.keys(review, base if obj["schema"] == SCHEMA else base + ("environment", "condition", "handling"))
            if (not r.text(review["reviewer"], 120) or review["focal"] not in ("unambiguous", "context_only")
                    or review["pose"] not in ("lateral", "oblique", "other", "unknown")
                    or type(review["visible_label_or_marker"]) is not bool):
                r.fail("Invalid preview review declaration")
            if obj["schema"] == SCHEMA_V2 and (review["environment"] not in ENVIRONMENT
                    or review["condition"] not in CONDITION or review["handling"] not in HANDLING):
                r.fail("Invalid natural-underwater modality declaration")
            box = review["box"]
            if box is not None and (not isinstance(box, list) or len(box) != 4
                    or any(type(x) is not int for x in box)
                    or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)):
                r.fail("Invalid normalized preview box")
    return obj["rows"]


def assess(im, reviews):
    # A fixed primary reason, not multiple-counted or a biological verdict.
    if s.norm(reviews[0]["reviewer"]) == s.norm(reviews[1]["reviewer"]):
        return "quarantine_same_reviewer", None
    # V2 explicitly separates environmental modality/condition from pose
    # and focus. Intact-looking does not establish that an animal was alive.
    # Ambiguous or incomplete visual information fails closed.
    if any("environment" in x for x in reviews):
        if not all(set(("environment", "condition", "handling")) <= set(x) for x in reviews):
            r.fail("Inconsistent natural-underwater modality declarations")
        if any(x["environment"] != "natural_underwater" for x in reviews):
            return "context_environment", None
        if any(x["condition"] != "apparently_intact" for x in reviews):
            return "context_condition", None
        if any(x["handling"] != "none_observed" for x in reviews):
            return "context_handling", None
    if any(x["visible_label_or_marker"] for x in reviews):
        return "quarantine_marker", None
    if any(x["focal"] != "unambiguous" for x in reviews):
        return "context_focal", None
    if any(x["pose"] not in ("lateral", "oblique") for x in reviews):
        return "context_pose", None
    if any(x["box"] is None for x in reviews):
        return "context_missing_box", None
    try:
        # The geometry validator retains its exact legacy schema. Forward
        # only geometry declarations after the V2 modality gate has passed.
        geometry_fields=("reviewer","focal","pose","box","visible_label_or_marker")
        box = s.union_boxes([{k:x[k] for k in geometry_fields} for x in reviews])
    except h.NasoFieldError as exc:
        if str(exc) == "Box agreement below fixed floor":
            return "context_iou", None
        if str(exc) == "Box area below fixed floor":
            return "context_area", None
        raise
    try:
        s.crop_image(im, box)
    except h.NasoFieldError as exc:
        if str(exc) == "Box crop below pixel floor":
            return "context_pixel_floor", None
        raise
    return "accepted_preview", box


def flags():
    return {"usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False,
            "source_labels_created": False, "original_acquisition_performed": False,
            "review_status": "externally_declared_not_authenticated", "rights_verified": False,
            "original_quality_verified": False}


def evaluate(fd, rows):
    counts, selected = Counter(), []
    for row in rows:
        data = v._private_read(fd, row["preview_file"], h.MAX_IMAGE_BYTES, "development preview")
        if len(data) != row["preview_bytes"]:
            r.fail("Preview byte count mismatch")
        v._pin(data, row["preview_sha256"], "development preview")
        try:
            im = v._image(data)
        except h.NasoFieldError:
            reason, box = "quarantine_invalid_image", None
        else:
            reason, box = assess(im, row["reviews"])
        counts[reason] += 1
        if box is not None:
            selected.append({"record_id": row["record_id"], "preview_sha256": row["preview_sha256"], "box": box})
    return counts, selected


def selection_manifest(pin, selected, schema=SCHEMA):
    if schema not in (SCHEMA,SCHEMA_V2):r.fail("Unknown preview gate selection schema")
    result={"schema": SELECTION if schema==SCHEMA else SELECTION_V2, "manifest_sha256": pin, "rule": RULE, **flags(), "rows": selected}
    if schema==SCHEMA_V2:
        result.update(target_modality="natural_underwater",modality_verified=False,
                      apparent_modality_gate="two_declarations_intact_no_handling_observed")
    return result


def run(root, file, pin, usage, output=None):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, file, MAX_JSON, "preview manifest")
        v._pin(raw, pin, "preview manifest")
        rows = manifest(raw)
        schema = h._json(raw, "preview gate manifest")["schema"]
        files = {row["preview_file"] for row in rows}
        if file in files or (output is not None and (v._name(output) in files or output == file
                                                    or v._exists_at(fd, output))):
            r.fail("Preview manifest/output must be distinct and output absent")
        counts, selected = evaluate(fd, rows)
        if output is not None:
            selection = selection_manifest(pin, selected,schema)
            r.output_file(fd, output, (h._canonical(selection)+"\n").encode("utf-8"))
    result = {"schema": schema, "manifest_sha256": pin, "rule": RULE, **flags(),
            "reviewed_previews": len(rows), "accepted_previews": len(selected),
            "context_previews": sum(n for reason,n in counts.items() if reason.startswith("context_")),
            "quarantined_previews": sum(n for reason,n in counts.items() if reason.startswith("quarantine_")),
            "primary_reason_counts": dict(counts), "private_selection_written": output is not None}
    if schema==SCHEMA_V2:
        result.update(target_modality="natural_underwater",modality_verified=False,
                      apparent_modality_gate="two_declarations_intact_no_handling_observed")
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid development preview gate arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--output", help="Optional new owner-only private selection basename")
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.manifest, a.manifest_sha256, a.usage, a.output)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, Warning):
        print("Preview gate blocked: invalid private files, declarations, or pins.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
