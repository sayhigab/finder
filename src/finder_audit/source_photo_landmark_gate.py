"""Offline geometric agreement of declared anatomical points; no anatomy or model inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_parts as p
from . import source_photo_registry as r
from . import source_photo_retrieval as s

SCHEMA = "finder-source-photo-landmark-gate-v1"
RULE = "two_readers_focal_pixels_corresponding_distance_le_5pct_diagonal_v1"
MAX_ROWS = 512
MAX_JSON = 4 * 1024 * 1024
VISIBILITY = ("observable", "indeterminate", "unobservable")
LANDMARKS = {"caudal_posterior": ("dorsal_distal_tip", "ventral_distal_tip", "deepest_concavity"),
             "dorsal_margin": ("anterior_visible_free_edge", "posterior_visible_free_edge", "outer_margin_x_midpoint")}


def marker(value):
    return type(value) is bool or value == "uncertain"


def check_region(readings, region, w, height):
    if readings is None:
        return
    if not isinstance(readings, list) or len(readings) != 2:
        r.fail("Exactly two landmark readings or null required")
    for reading in readings:
        r.keys(reading, ("reviewer", "visibility", "visible_label_or_marker", "box", "landmarks"))
        box = reading["box"]
        if (not r.text(reading["reviewer"], 120) or reading["visibility"] not in VISIBILITY
                or not marker(reading["visible_label_or_marker"])
                or (box is not None and (not isinstance(box, list) or len(box) != 4
                    or any(type(x) is not int for x in box)
                    or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)))):
            r.fail("Malformed baseline region declaration")
        r.keys(reading["landmarks"], LANDMARKS[region])
        for name in LANDMARKS[region]:
            point = reading["landmarks"][name]
            r.keys(point, ("visibility", "visible_label_or_marker", "point"))
            coord = point["point"]
            if (point["visibility"] not in VISIBILITY or not marker(point["visible_label_or_marker"])
                    or (point["visibility"] == "observable" and (not isinstance(coord, list) or len(coord) != 2
                        or any(type(x) is not int for x in coord) or not (0 <= coord[0] < w and 0 <= coord[1] < height)))
                    or (point["visibility"] != "observable" and coord is not None)):
                r.fail("Malformed focal pixel landmark declaration")


def manifest(raw):
    obj = h._json(raw, "landmark manifest")
    r.keys(obj, ("schema", "usage", "rows"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE or not isinstance(obj["rows"], list)
            or not 1 <= len(obj["rows"]) <= MAX_ROWS):
        r.fail("Invalid bounded landmark manifest")
    used = [set(),set(),set()]
    for row in obj["rows"]:
        r.keys(row, ("record_id", "focal_file", "focal_sha256", "focal_bytes", "focal_width", "focal_height", "regions"))
        keys = (v._name(row["record_id"]), v._name(row["focal_file"]), row["focal_sha256"])
        w, height = row["focal_width"], row["focal_height"]
        if (not h._sha(keys[2]) or type(row["focal_bytes"]) is not int or not 0 < row["focal_bytes"] <= h.MAX_IMAGE_BYTES
                or type(w) is not int or type(height) is not int or w <= 0 or height <= 0 or w*height > h.MAX_IMAGE_PIXELS
                or not isinstance(row["regions"], dict) or set(row["regions"]) != set(LANDMARKS)):
            r.fail("Invalid focal bytes/dimensions or landmark regions")
        for key, seen in zip(keys, used):
            if key in seen:
                r.fail("Duplicate focal identity")
            seen.add(key)
        for region, readings in row["regions"].items():
            check_region(readings, region, w, height)
    return obj["rows"]


def usable(point):
    return point["visibility"] == "observable" and point["visible_label_or_marker"] is False and point["point"] is not None


def region_result(image, region, readings):
    if readings is None:
        return False, False, {}, "missing_region_readings"
    # Strict schema previously checked both declarations, even if one is unusable.
    if s.norm(readings[0]["reviewer"]) == s.norm(readings[1]["reviewer"]):
        return False, False, {}, "same_reviewer"
    baseline = [{key: read[key] for key in ("reviewer", "visibility", "visible_label_or_marker", "box")}
                for read in readings]
    union = p.region_box(baseline)
    baseline_pass = union is not None and p.crop_region(image, union) is not None
    w, height = image.size
    results = {}
    for name in LANDMARKS[region]:
        a, b = (read["landmarks"][name] for read in readings)
        if not usable(a) or not usable(b):
            results[name] = "unavailable_or_marked"
        else:
            dx, dy = a["point"][0]-b["point"][0], a["point"][1]-b["point"][1]
            # Exact integer arithmetic, inclusive five percent of diagonal.
            results[name] = "within_threshold" if 400*(dx*dx+dy*dy) <= w*w+height*height else "outside_threshold"
    if region == "dorsal_margin" and any(not usable(read["landmarks"][endpoint]) for read in readings
            for endpoint in LANDMARKS[region][:2]):
        results["outer_margin_x_midpoint"] = "unavailable_or_marked"
    # A marked region is not rescued by unmarked point declarations. A region
    # box failing IoU, area, visibility or pixel floor is a separate result.
    if any(read["visible_label_or_marker"] is not False for read in readings):
        return baseline_pass, False, {name: "unavailable_or_marked" for name in results}, "region_marker"
    complete = all(value == "within_threshold" for value in results.values())
    reason = ("all_three_corresponding_points_within_threshold" if complete else
              "landmark_unavailable" if "unavailable_or_marked" in results.values() else "landmark_distance_exceeded")
    return baseline_pass, complete, results, reason


def run(root, filename, pin, usage):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, filename, MAX_JSON, "landmark manifest")
        v._pin(raw, pin, "landmark manifest")
        rows = manifest(raw)
        if filename in {row["focal_file"] for row in rows}:
            r.fail("Distinct manifest and focal files required")
        coverage = {region: {"baseline_box_agreement": 0, "all_three_landmarks_agreement": 0,
                             "both_agree": 0, "box_only_agrees": 0, "landmarks_only_agree": 0, "neither_agrees": 0,
                             "landmark_reason_counts": Counter(),
                             "point_agreement_counts": {name: Counter() for name in points}}
                    for region,points in LANDMARKS.items()}
        for row in rows:
            data = v._private_read(fd, row["focal_file"], h.MAX_IMAGE_BYTES, "development focal")
            v._pin(data, row["focal_sha256"], "development focal")
            if len(data) != row["focal_bytes"]:
                r.fail("Focal byte count mismatch")
            im = v._image(data)
            if im.size != (row["focal_width"],row["focal_height"]):
                r.fail("Focal dimensions do not match oriented image")
            for region, readings in row["regions"].items():
                baseline, landmarks, points, reason = region_result(im, region, readings)
                item = coverage[region]
                item["baseline_box_agreement"] += baseline
                item["all_three_landmarks_agreement"] += landmarks
                cross = "both_agree" if baseline and landmarks else "box_only_agrees" if baseline else "landmarks_only_agree" if landmarks else "neither_agrees"
                item[cross] += 1
                item["landmark_reason_counts"][reason] += 1
                for name, point_counts in item["point_agreement_counts"].items():
                    point_counts[points.get(name, "unavailable_or_marked")] += 1
    return {"schema": SCHEMA, "usage": r.USAGE, "rule": RULE, "baseline_rule": p.RULE, "manifest_sha256": pin,
            "status": "development_geometry_agreement_only", "review_status": "externally_declared_not_authenticated",
            "anatomy_verified": False, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "identified_taxon": None, "supported_taxonomic_rank": None,
            "focal_images": len(rows), "regions": coverage}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid landmark gate arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.manifest, a.manifest_sha256, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, Warning):
        print("Landmark gate blocked: invalid private focal images, declarations, geometry, or pins.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
