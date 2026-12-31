"""Development-only comparison of frozen focal and manually reviewed region retrieval."""
import argparse
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from .source_photo_query import CONFIG_SHA256

SCHEMA = "finder-source-photo-regions-v1"
RULE = "focal_exif_crop_normalized_1000_union_iou70_area2_min50x30"
REGIONS = ("caudal_posterior", "dorsal_margin")
METHODS = ("dinov2_focal", "dinov2_region_equal", "dinov2_body_region_hybrid")


def region_box(readings):
    """Return an agreed region union, or None for absent/unusable declaration."""
    if readings is None or not isinstance(readings, list) or len(readings) != 2:
        return None
    names, boxes = set(), []
    for reading in readings:
        r.keys(reading, ("reviewer", "visibility", "visible_label_or_marker", "box"))
        name = reading["reviewer"]
        box = reading["box"]
        if (not r.text(name, 120) or reading["visibility"] not in
                ("observable", "unobservable", "indeterminate")
                or not (type(reading["visible_label_or_marker"]) is bool
                        or reading["visible_label_or_marker"] == "uncertain")):
            r.fail("Malformed region declaration")
        if box is not None and (not isinstance(box, list) or len(box) != 4
                or any(type(x) is not int for x in box)
                or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)):
            r.fail("Malformed normalized region box")
        if (s.norm(name) in names or reading["visibility"] != "observable"
                or reading["visible_label_or_marker"] is not False or box is None):
            return None
        names.add(s.norm(name))
        boxes.append(box)
    a, b = boxes
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    if 100 * intersection < 70 * (s.area(a) + s.area(b) - intersection):
        return None
    union = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    return union if s.area(union) >= 20_000 else None


def read_regions(raw, registry_pin, boxes_pin, gallery):
    obj = h._json(raw, "region manifest")
    r.keys(obj, ("schema", "usage", "exposure", "registry_sha256", "boxes_sha256",
                 "region_rule", "regions_frozen_before_scores", "rows"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE
            or obj["exposure"] != "previously_viewed"
            or obj["registry_sha256"] != registry_pin or obj["boxes_sha256"] != boxes_pin
            or obj["region_rule"] != RULE or obj["regions_frozen_before_scores"] is not True
            or not isinstance(obj["rows"], list) or len(obj["rows"]) > s.MAX_BOX_ROWS):
        r.fail("Invalid development region manifest")
    known = {row["record_id"]: row for row in gallery}
    seen, approved = set(), {}
    for row in obj["rows"]:
        r.keys(row, ("record_id", "original_sha256", "regions"))
        token = v._name(row["record_id"])
        regions = row["regions"]
        if (token in seen or token not in known or row["original_sha256"] != known[token]["sha256"]
                or not isinstance(regions, dict) or set(regions) - set(REGIONS)):
            r.fail("Region review must bind a unique approved focal original")
        seen.add(token)
        unions = {region: region_box(regions.get(region)) for region in REGIONS}
        if all(box is not None for box in unions.values()):
            approved[token] = unions
    return approved, len(known)-len(seen), len(seen)-len(approved)


def crop_region(focal, box):
    w, height = focal.size
    x0, y0, x1, y1 = box
    rect = (x0*w//1000, y0*height//1000, (x1*w+999)//1000, (y1*height+999)//1000)
    if rect[2]-rect[0] < 50 or rect[3]-rect[1] < 30:
        return None
    return focal.crop(rect)


def read_focal(fd, row, box):
    raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
    if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
        r.fail("Development original bytes mismatch")
    return s.crop_image(v._image(raw), box)


def query_support(rows):
    supported, missing_match, missing_contrast = [], 0, 0
    for i, q in enumerate(rows):
        label = q["taxon"]["name"]
        if label not in s.TARGETS:
            continue
        gallery = [j for j, row in enumerate(rows) if s.allowed(q, row)]
        same = any(rows[j]["taxon"]["name"] == label for j in gallery)
        other = any(rows[j]["taxon"]["name"] != label for j in gallery)
        missing_match += not same
        missing_contrast += not other
        if same and other:
            supported.append((i, gallery))
    return supported, missing_match, missing_contrast


def similarity(a, b, method):
    body = float(np.dot(a["focal"], b["focal"]))
    if method == "dinov2_focal":
        return body
    tail = float(np.dot(a["caudal_posterior"], b["caudal_posterior"]))
    dorsal = float(np.dot(a["dorsal_margin"], b["dorsal_margin"]))
    result = .5 * (tail + dorsal) if method == "dinov2_region_equal" else .5 * body + .25 * tail + .25 * dorsal
    if not np.isfinite(result):
        r.fail("Invalid similarity")
    return result


def compare(rows, features, supported, *, methods=METHODS, similarity_fn=similarity):
    result = {}
    for method in methods:
        hits = 0
        for i, gallery in supported:
            j = min(gallery, key=lambda j: (-similarity_fn(features[i], features[j], method), rows[j]["sha256"]))
            hits += rows[i]["taxon"]["name"] == rows[j]["taxon"]["name"]
        result[method] = {"nominal_neighbor_hits": hits, "supported_queries": len(supported)}
    return result


def reviewed_regions(fd, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, ancillary):
    _, gallery, boxes, _ = s.reviewed_gallery(fd, registry, registry_pin, boxes_file, boxes_pin, ancillary)
    raw = v._private_read(fd, regions_file, d.MAX_MANIFEST, "development region manifest")
    v._pin(raw, regions_pin, "development region manifest")
    regions, missing, unusable = read_regions(raw, registry_pin, boxes_pin, gallery)
    rows = []
    pixel_floor = 0
    # Determine the complete common set before any encoder or comparison.
    for row in gallery:
        token = row["record_id"]
        if token not in regions:
            continue
        focal = read_focal(fd, row, boxes[token])
        if any(crop_region(focal, regions[token][part]) is None for part in REGIONS):
            pixel_floor += 1
            continue
        rows.append(row)
    return rows, boxes, regions, {"reviewed_focal_assets": len(gallery),
                                  "missing_region_reviews": missing,
                                  "unusable_region_reviews": unusable,
                                  "below_region_pixel_floor": pixel_floor}


def run(root, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin,
        weights, config, usage):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    ancillary = [registry, boxes_file, regions_file, weights, config]
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        rows, boxes, regions, counts = reviewed_regions(
            fd, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, ancillary)
        supported, no_match, no_contrast = query_support(rows)
        labels = len({rows[i]["taxon"]["name"] for i, _ in supported})
        enough = labels >= 2 and bool(supported)
        result = {}
        with patch.object(socket.socket, "connect", d._network_blocked), patch.object(socket, "create_connection", d._network_blocked):
            config_data = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
            v._pin(config_data, CONFIG_SHA256, "encoder config")
            weight_data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
            h._validate_backbone_config_bytes(config_data)
            h._validate_backbone_weight_bytes(weight_data)
            if enough:
                import torch
                torch.set_num_threads(1)
                torch.set_num_interop_threads(1)
                model = h.load_backbone_bytes(weight_data, config_data)
                features = []
                for row in rows:
                    token = row["record_id"]
                    focal = read_focal(fd, row, boxes[token])
                    feat = {"focal": d._dino_descriptor(model, focal)}
                    for part in REGIONS:
                        image = crop_region(focal, regions[token][part])
                        if image is None:
                            r.fail("Region pixel floor changed")
                        feat[part] = d._dino_descriptor(model, image)
                    features.append(feat)
                result = compare(rows, features, supported)
    n_targets = sum(row["taxon"]["name"] in s.TARGETS for row in rows)
    return {"schema": "finder-source-photo-region-comparison-v1",
            "status": "development_nominal_comparison" if enough else "abstain",
            "reason": "previously_viewed_not_independent" if enough else "insufficient_common_support",
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin, "regions_sha256": regions_pin,
            "encoder": {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                        "weights_sha256": h.BACKBONE_SHA256, "config_sha256": CONFIG_SHA256},
            **counts,
            "common_target_assets": n_targets, "common_control_assets": len(rows)-n_targets,
            "supported_target_taxa": labels, "supported_queries": len(supported),
            "unsupported_queries": n_targets-len(supported), "queries_without_nominal_match": no_match,
            "queries_without_contrast": no_contrast, "comparisons": result}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "regions", "regions-sha256",
                 "backbone", "backbone-config"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.regions, a.regions_sha256, a.backbone, a.backbone_config, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError):
        print("Development region comparison blocked: invalid private inputs, pins, or local encoder.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
