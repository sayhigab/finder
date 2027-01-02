"""Previously-viewed Acanthurus source-photo retrieval, never scientific evaluation."""
import argparse
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import source_photo_registry as r
from . import source_photo_components as c
from . import naso_field_head as h
from . import naso_field_views as v

SCHEMA = "finder-source-photo-boxes-v1"
RULE = "exif_oriented_normalized_1000_union_iou70_area5_min160x90"
TARGETS = frozenset("Acanthurus " + x for x in ("bahianus", "chirurgus", "coeruleus"))
CONTROL = "Acanthurus tractus"
LABELS = TARGETS | {CONTROL}
STATES = {"dev_visual_reviewed", "contextual_visual_reviewed"}
MODALITIES = {"natural_underwater", "natural_underwater_school_context"}
MAX_BOX_ROWS = 512


def norm(value):
    return " ".join(value.casefold().split())


def area(box):
    return (box[2] - box[0]) * (box[3] - box[1])


def union_boxes(readings):
    if not isinstance(readings, list) or len(readings) != 2:
        r.fail("Exactly two box reviews required")
    reviewers, boxes = set(), []
    for reading in readings:
        r.keys(reading, ("reviewer", "focal", "pose", "box", "visible_label_or_marker"))
        name = reading["reviewer"]
        if (not r.text(name, 120) or norm(name) in reviewers
                or reading["visible_label_or_marker"] is not False
                or reading["focal"] != "unambiguous"
                or reading["pose"] not in ("lateral", "oblique")):
            r.fail("Two distinct focal/pose declarations required")
        reviewers.add(norm(name))
        box = reading["box"]
        if (not isinstance(box, list) or len(box) != 4
                or any(type(x) is not int for x in box)
                or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)):
            r.fail("Invalid normalized box")
        boxes.append(box)
    a, b = boxes
    intersection = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))
    if 100 * intersection < 70 * (area(a) + area(b) - intersection):
        r.fail("Box agreement below fixed floor")
    box = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]))
    if area(box) < 50_000:
        r.fail("Box area below fixed floor")
    return box


def boxes_manifest(raw, registry_pin, eligible):
    obj = h._json(raw, "source box manifest")
    r.keys(obj, ("schema", "usage", "exposure", "registry_sha256", "crop_rule",
                 "boxes_frozen_before_scores", "rows"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE
            or obj["exposure"] != "previously_viewed" or obj["registry_sha256"] != registry_pin
            or obj["crop_rule"] != RULE or obj["boxes_frozen_before_scores"] is not True
            or not isinstance(obj["rows"], list) or len(obj["rows"]) > MAX_BOX_ROWS):
        r.fail("Invalid development box manifest")
    boxes = {}
    for row in obj["rows"]:
        r.keys(row, ("record_id", "original_sha256", "readings"))
        token = v._name(row["record_id"])
        if token in boxes or token not in eligible or row["original_sha256"] != eligible[token]["sha256"]:
            r.fail("Box review does not bind a unique eligible original")
        boxes[token] = union_boxes(row["readings"])
    return boxes


def crop_image(im, box):
    w, height = im.size
    x0, y0, x1, y1 = box
    # Inclusive boundary in normalized space, half-open in PIL pixels.
    # Round outward to avoid clipping the reviewers' declared focal box.
    rect = (x0*w//1000, y0*height//1000, (x1*w+999)//1000, (y1*height+999)//1000)
    if rect[2]-rect[0] < 160 or rect[3]-rect[1] < 90:
        r.fail("Box crop below pixel floor")
    return im.crop(rect)


def allowed(a, b):
    return (a["sha256"] != b["sha256"]
            and a["source_event"] is not None and b["source_event"] is not None
            and a["source_event"] != b["source_event"]
            and a["photo_credit"] is not None and b["photo_credit"] is not None
            and norm(a["photo_credit"]) != norm(b["photo_credit"]))


# Compare only outside the complete declared provenance component, including
# excluded and held registry rows. Missing event/credit on any member of the
# query component prevents a defensible leave-component-out comparison.
COMPARISON_RULE = "leave_declared_provenance_component_out_v2"


def comparison_support(rows, all_rows):
    mapping = c.components(all_rows, c.CURRENT_POLICY)
    if any(row["record_id"] not in mapping for row in rows):
        r.fail("Comparison rows must belong to the complete registry")
    incomplete = {mapping[row["record_id"]] for row in all_rows
                  if row["source_event"] is None or row["photo_credit"] is None}
    supported, no_match, no_contrast = [], 0, 0
    for i, q in enumerate(rows):
        label = q["taxon"]["name"]
        if label not in TARGETS:
            continue
        group = mapping[q["record_id"]]
        gallery = [] if group in incomplete else [
            j for j, item in enumerate(rows)
            if allowed(q, item) and mapping[item["record_id"]] != group]
        same = any(rows[j]["taxon"]["name"] == label for j in gallery)
        other = any(rows[j]["taxon"]["name"] != label for j in gallery)
        no_match += not same
        no_contrast += not other
        if same and other:
            supported.append((i, gallery))
    return supported, no_match, no_contrast


def aggregate(rows, features, methods, all_rows):
    supported, no_match, no_contrast = comparison_support(rows, all_rows)
    result = {}
    for view in ("whole", "crop"):
        result[view] = {}
        for method in methods:
            hits = 0
            for i, gallery in supported:
                j = min(gallery, key=lambda j: (-float(np.dot(features[i][view][method],
                                                               features[j][view][method])),
                                                 rows[j]["sha256"]))
                hits += rows[i]["taxon"]["name"] == rows[j]["taxon"]["name"]
            result[view][method] = {"nominal_neighbor_hits": hits, "supported_queries": len(supported)}
    targets = sum(x["taxon"]["name"] in TARGETS for x in rows)
    return {"target_assets": targets, "control_assets": len(rows)-targets,
            "supported_queries": len(supported), "unsupported_queries": targets-len(supported),
            "queries_without_nominal_match": no_match, "queries_without_contrast": no_contrast,
            "comparisons": result}


def unlinked_context_tokens(rows):
    from . import source_photo_rights_hold as rights
    seeds = {row["record_id"] for row in rows if row["modality"] == r.UNLINKED_CONTEXT}
    return rights.linked_digital_tokens(rows, seeds) if seeds else set()


def reviewed_gallery(fd, registry, registry_pin, boxes_file, boxes_pin, ancillary,
                     hold_file=None, hold_pin=None, *, allow_held_boxes=False, query_pin=None,
                     require_context_holds=False):
    if (hold_file is None) != (hold_pin is None) or (allow_held_boxes and hold_file is None):
        r.fail("Both rights hold manifest and pin required")
    if hold_file is not None and (hold_file not in ancillary or hold_file in (registry, boxes_file)):
        r.fail("Distinct rights hold manifest required")
    for name in ancillary:
        v._name(name)
    obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
    if set(ancillary) & {x["file"] for x in obj["rows"]}:
        r.fail("Ancillary files cannot be photo files")
    if query_pin is not None:
        r.reject_source_taxon_conflict(obj["rows"], query_pin)
    # Documentary captions without individual linkage are never eligible
    # for visual scoring, including direct query paths bypassing upload.
    unlinked = unlinked_context_tokens(obj["rows"])
    if query_pin is not None and any(row["record_id"] in unlinked and row["sha256"] == query_pin
                                     for row in obj["rows"]):
        r.fail("Query matches documentary context without individual linkage")
    # Direct queries (with or without cache) and new gallery builds must
    # use the same current hold gate for contextual and disputed material. An old
    # historical aggregate without a query is not a current rights check.
    if (hold_file is None and (query_pin is not None or require_context_holds)
            and (any(row["modality"] in r.CONTEXT_MODALITIES for row in obj["rows"])
                 or any(r.source_taxon_conflicts(obj["rows"])))):
        r.fail("Current rights hold manifest required for contextual or disputed sources")
    reached, held, inspections = set(), {}, {}
    if hold_file is not None:
        # Local import avoids the existing retrieval/rights-filter dependency
        # cycle. Bind the hold before opening any source image.
        from . import source_photo_rights_hold as rights
        raw = v._private_read(fd, hold_file, rights.MAX_JSON, "rights hold manifest")
        v._pin(raw, hold_pin, "rights hold manifest")
        held = rights.read_holds(raw, registry_pin, obj["rows"])
        reached = rights.linked_digital_tokens(obj["rows"], held)
        if query_pin is not None and any(x["record_id"] in reached and x["sha256"] == query_pin for x in obj["rows"]):
            r.fail("Query matches a declared held digital identity")
        if not isinstance(obj["audit"], dict):
            r.fail("Malformed historical registry audit")
        for token in reached:
            prior = obj["audit"].get(token)
            r.keys(prior, ("state", "reasons", "image", "representative"))
            inspections[token] = prior["image"]
    # All original bytes are still verified. Historical image inspections
    # are reused ONLY for held identities, never for a visual candidate.
    audit = r.summarize(fd, obj["rows"], historical_inspections=inspections)
    if h._canonical(audit) != h._canonical(obj["audit"]):
        r.fail("Registry audit differs from its originals")
    eligible = {x["record_id"]: x for x in obj["rows"]
                if (allow_held_boxes or x["record_id"] not in reached)
                and x["record_id"] not in unlinked
                and x["modality"] in MODALITIES and x["taxon"]["rank"] == "species"
                and x["taxon"]["name"] in LABELS and audit[x["record_id"]]["state"] in STATES}
    raw = v._private_read(fd, boxes_file, d.MAX_MANIFEST, "source box manifest")
    v._pin(raw, boxes_pin, "source box manifest")
    boxes = boxes_manifest(raw, registry_pin, eligible)
    if allow_held_boxes:
        # Only the offline metadata filter may admit held box declarations
        # so it can remove them. No inference caller may use this mode.
        rights.require_all_linked_gallery_held(obj["rows"], held, set(boxes))
    rows = [eligible[k] for k in sorted(boxes)]
    return obj, rows, boxes, len(eligible)


def run(root, registry, registry_pin, boxes_file, boxes_pin, weights=None, config=None, *, hold_file, hold_pin):
    if (weights is None) != (config is None):
        r.fail("Both pinned local encoder files required")
    if hold_file is None or hold_pin is None:
        r.fail("Current rights hold manifest and pin required")
    ancillary = [registry, boxes_file, hold_file] + ([] if weights is None else [weights, config])
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct input basenames required")
    with v._root_fd(root) as fd:
        obj, rows, boxes, eligible_count = reviewed_gallery(fd, registry, registry_pin, boxes_file, boxes_pin, ancillary, hold_file, hold_pin)
        features = []
        encoder = None
        with patch.object(socket.socket, "connect", d._network_blocked), patch.object(socket, "create_connection", d._network_blocked):
            model = None
            if weights is not None:
                # Read once; report the hash of the actual config supplied to the
                # existing pinned byte-only loader (no TOCTOU second config read).
                config_data = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
                weight_data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
                h._validate_backbone_config_bytes(config_data)
                h._validate_backbone_weight_bytes(weight_data)
                encoder = {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                           "weights_sha256": h.BACKBONE_SHA256,
                           "config_sha256": h._digest(config_data)}
                if rows:
                    import torch
                    d.configure_cpu_threads(torch)
                    model = h.load_backbone_bytes(weight_data, config_data)
            for row in rows:
                raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
                if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
                    r.fail("Development original bytes mismatch")
                im = v._image(raw)
                f = {}
                for view, image in (("whole", im), ("crop", crop_image(im, boxes[row["record_id"]]))):
                    entry = d.descriptors(image)
                    if model is not None:
                        entry["dinov2_frozen"] = d._dino_descriptor(model, image)
                    if not all(np.isfinite(z).all() for z in entry.values()):
                        r.fail("Invalid descriptor")
                    f[view] = entry
                features.append(f)
    methods = d.METHODS if weights is None else (*d.METHODS, "dinov2_frozen")
    return {"schema": "finder-source-photo-retrieval-aggregate-v1",
            "status": "previously_viewed_nominal_development_only",
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "rights_hold_manifest_sha256": hold_pin, "encoder": encoder,
            "eligible_registry_assets": eligible_count,
            "assets_without_box_review": eligible_count-len(rows),
            "contextual_assets": sum(x["modality"] in r.CONTEXT_MODALITIES for x in rows),
            "comparison_rule": COMPARISON_RULE,
            **aggregate(rows, features, methods, obj["rows"])}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--backbone")
    p.add_argument("--backbone-config")
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.backbone, a.backbone_config,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError):
        print("Source-photo development retrieval blocked: invalid private inputs, pins, or crop.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
