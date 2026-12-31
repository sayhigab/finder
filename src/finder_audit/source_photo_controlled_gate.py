"""Offline controlled lateral preview triage, separate from natural field intake."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import source_photo_preview_gate as p

SCHEMA = "finder-source-photo-controlled-preview-v1"
SELECTION = "finder-source-photo-controlled-selection-v1"
RULE = "controlled_lateral_iou70_area5_min160x90_marker_clearance10_outward_pixels"
MARGIN = 10
MARKERS = ("none_visible", "localized_complete", "unknown_or_unlocalized")
MAX_MARKERS = 32


def valid_box(box):
    return (isinstance(box, list) and len(box) == 4
            and all(type(x) is int for x in box)
            and 0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)


def manifest(raw):
    obj = h._json(raw, "controlled preview manifest")
    r.keys(obj, ("schema", "usage", "rows"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE
            or not isinstance(obj["rows"], list) or not 1 <= len(obj["rows"]) <= p.MAX_ROWS):
        r.fail("Invalid bounded controlled preview manifest")
    seen = [set(), set(), set()]
    for row in obj["rows"]:
        r.keys(row, ("record_id", "preview_file", "preview_sha256", "preview_bytes", "reviews"))
        keys = (v._name(row["record_id"]), v._name(row["preview_file"]), row["preview_sha256"])
        if not h._sha(keys[2]) or type(row["preview_bytes"]) is not int or not 0 < row["preview_bytes"] <= h.MAX_IMAGE_BYTES:
            r.fail("Invalid controlled preview identity or byte bound")
        for key, group in zip(keys, seen):
            if key in group:
                r.fail("Duplicate preview identity")
            group.add(key)
        if not isinstance(row["reviews"], list) or len(row["reviews"]) != 2:
            r.fail("Exactly two controlled preview reviews required")
        for review in row["reviews"]:
            r.keys(review, ("reviewer", "environment", "condition", "handling", "focal", "pose", "box", "marker_status", "marker_boxes"))
            if (not r.text(review["reviewer"], 120) or review["environment"] not in p.ENVIRONMENT
                    or review["condition"] not in p.CONDITION or review["handling"] not in p.HANDLING
                    or review["focal"] not in ("unambiguous", "context_only")
                    or review["pose"] not in ("lateral", "oblique", "other", "unknown")
                    or (review["box"] is not None and not valid_box(review["box"]))
                    or review["marker_status"] not in MARKERS):
                r.fail("Invalid controlled preview declaration")
            boxes = review["marker_boxes"]
            if not isinstance(boxes, list) or len(boxes) > MAX_MARKERS or not all(valid_box(b) for b in boxes):
                r.fail("Invalid controlled marker boxes")
            if ((review["marker_status"] == "none_visible" and boxes)
                    or (review["marker_status"] == "localized_complete" and not boxes)):
                r.fail("Inconsistent controlled marker declaration")
    return obj["rows"]


def pixel_rect(box, size):
    w, ht = size
    return (box[0]*w//1000, box[1]*ht//1000, (box[2]*w+999)//1000, (box[3]*ht+999)//1000)


def intersect_or_touch(a, b):
    return max(a[0], b[0]) <= min(a[2], b[2]) and max(a[1], b[1]) <= min(a[3], b[3])


def assess(im, reviews):
    if s.norm(reviews[0]["reviewer"]) == s.norm(reviews[1]["reviewer"]):
        return "quarantine_same_reviewer", None
    for key, target in (("environment", "controlled"), ("condition", "apparently_intact"),
                        ("handling", "none_observed"), ("focal", "unambiguous"), ("pose", "lateral")):
        if any(x[key] != target for x in reviews):
            return "context_"+key, None
    if any(x["box"] is None for x in reviews):
        return "context_missing_box", None
    if any(x["marker_status"] == "unknown_or_unlocalized" for x in reviews):
        return "quarantine_unknown_marker", None
    if reviews[0]["marker_status"] != reviews[1]["marker_status"]:
        return "quarantine_marker_disagreement", None
    # Reuse the existing two-reader focal geometry (not its no-marker assertion).
    geometry = [{k:x[k] for k in ("reviewer", "focal", "pose", "box")} | {"visible_label_or_marker": False} for x in reviews]
    try:
        box = s.union_boxes(geometry)
        s.crop_image(im, box)
    except h.NasoFieldError as exc:
        reason = {"Box agreement below fixed floor": "context_iou", "Box area below fixed floor": "context_area",
                  "Box crop below pixel floor": "context_pixel_floor"}.get(str(exc))
        if reason is None:
            raise
        return reason, None
    # Conservatively include all marker regions identified by either reader.
    # Compare outward-rounded pixels, and a fixed additional normalized margin.
    padded = [max(0, box[0]-MARGIN), max(0, box[1]-MARGIN), min(1000, box[2]+MARGIN), min(1000, box[3]+MARGIN)]
    focal_guard = pixel_rect(padded, im.size)
    if any(intersect_or_touch(focal_guard, pixel_rect(b, im.size)) for x in reviews for b in x["marker_boxes"]):
        return "quarantine_marker_near_focal", None
    return "accepted_controlled_preview", box


def flags():
    return {**p.flags(), "target_modality": "controlled_lateral", "modality_verified": False,
            "marker_absence_certified": False, "life_stage_verified": False, "preservation_verified": False}


def run(root, file, pin, usage, output=None):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, file, p.MAX_JSON, "controlled preview manifest")
        v._pin(raw, pin, "controlled preview manifest")
        rows = manifest(raw)
        files = {row["preview_file"] for row in rows}
        if file in files or (output is not None and (v._name(output) in files or output == file or v._exists_at(fd, output))):
            r.fail("Preview manifest/output must be distinct and output absent")
        counts, selected = Counter(), []
        for row in rows:
            data = v._private_read(fd, row["preview_file"], h.MAX_IMAGE_BYTES, "controlled development preview")
            if len(data) != row["preview_bytes"]:
                r.fail("Preview byte count mismatch")
            v._pin(data, row["preview_sha256"], "controlled development preview")
            try:
                im = v._image(data)
            except h.NasoFieldError:
                reason, box = "quarantine_invalid_image", None
            else:
                reason, box = assess(im, row["reviews"])
            counts[reason] += 1
            if box is not None:
                selected.append({"record_id":row["record_id"], "preview_sha256":row["preview_sha256"], "box":box})
        if output is not None:
            selection = {"schema":SELECTION, "manifest_sha256":pin, "rule":RULE, **flags(), "rows":selected}
            r.output_file(fd, output, (h._canonical(selection)+"\n").encode("utf-8"))
    return {"schema":SCHEMA, "manifest_sha256":pin, "rule":RULE, **flags(),
            "reviewed_previews":len(rows), "accepted_previews":len(selected),
            "context_previews":sum(n for reason,n in counts.items() if reason.startswith("context_")),
            "quarantined_previews":sum(n for reason,n in counts.items() if reason.startswith("quarantine_")),
            "primary_reason_counts":dict(counts), "private_selection_written":output is not None}


def main(argv=None):
    parser = p.Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--output")
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.manifest, a.manifest_sha256, a.usage, a.output)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, Warning):
        print("Controlled preview gate blocked: invalid private files, declarations, or pins.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
