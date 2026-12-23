"""Independent decimal check for the pinned ENA24 public metadata snapshot."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys

SOURCE_SHA = "8b426c87c948ab91dda10e5b210fc469db8b0c095a15cc7c03bb4ddceffa3160"


def check(source_path, report_path):
    raw = Path(source_path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Unexpected ENA24 source snapshot")
    source = json.loads(raw, parse_float=Decimal)
    report = json.loads(Path(report_path).read_text())
    if report["source_sha256"]["metadata"] != SOURCE_SHA:
        raise ValueError("Report source digest mismatch")
    dimensions = {i["id"]: (i["width"], i["height"]) for i in source["images"]}
    valid, outside = set(), set()
    counts = Counter()
    for a in source["annotations"]:
        x, y, w, h = map(Decimal, a["bbox"])
        W, H = dimensions[a["image_id"]]
        if min(x, y) < 0 or min(w, h) <= 0:
            raise ValueError("Unexpected nonpositive or negative geometry")
        right, bottom = x+w > W, y+h > H
        if right or bottom:
            outside.add(a["image_id"])
            counts["outside"] += 1
            counts["right_only"] += right and not bottom
        else:
            valid.add(a["image_id"])
            counts["valid"] += 1
    expected = report["box_geometry"]
    if (counts["valid"] != expected["annotation_states"]["valid_absolute"]
            or counts["outside"] != expected["annotation_states"]["out_of_bounds"]
            or len(valid) != expected["images_with_bounded_boxes"]):
        raise ValueError("Independent check disagrees with Finder")
    return {**counts, "images_with_valid_box": len(valid),
            "images_with_outside_box": len(outside),
            "images_with_outside_but_no_valid_box": len(outside-valid)}


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: ena24_box_check.py source.json coco_camtrap.json")
    print(json.dumps(check(*sys.argv[1:]), indent=2))
