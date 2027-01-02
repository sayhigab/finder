"""Offline external development region query against a pinned gallery; always abstains."""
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
from . import source_photo_parts as p
from . import source_photo_query as q
from . import source_photo_registry as r
from . import source_photo_retrieval as s

SCHEMA = "finder-source-photo-region-query-v1"
RESULT_SCHEMA = "finder-source-photo-region-query-result-v1"
RULE = "external_challenge_fixed_gallery_focal_region_equal_hybrid_v1"
CONFIG_SHA256 = q.CONFIG_SHA256
CAUDAL_RULE = "external_challenge_fixed_joint_gallery_focal_caudal_hybrid_v1"
CAUDAL_METHODS = ("dinov2_focal", "dinov2_caudal_only", "dinov2_body_caudal_hybrid")
POLICIES = ("both", "caudal_only")


def query_review(raw, registry, registry_pin, boxes, boxes_pin, regions_pin, region_policy="both"):
    obj = h._json(raw, "challenge region review")
    r.keys(obj, ("schema", "usage", "exposure", "registry_sha256", "boxes_sha256", "regions_sha256",
                 "role", "record_id", "original_sha256", "crop_rule", "region_rule",
                 "regions_frozen_before_scores", "focal_readings", "regions"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE or obj["exposure"] != "previously_viewed"
            or obj["registry_sha256"] != registry_pin or obj["boxes_sha256"] != boxes_pin
            or obj["regions_sha256"] != regions_pin or obj["role"] != "challenge"
            or obj["crop_rule"] != s.RULE or obj["region_rule"] != p.RULE
            or obj["regions_frozen_before_scores"] is not True
            or not isinstance(obj["regions"], dict) or set(obj["regions"]) - set(p.REGIONS)
            or (region_policy == "both" and set(obj["regions"]) != set(p.REGIONS))):
        r.fail("Invalid challenge review bindings")
    token = v._name(obj["record_id"])
    row = next((row for row in registry["rows"] if row["record_id"] == token), None)
    if (row is None or token in boxes or row["sha256"] != obj["original_sha256"]
            or token in s.unlinked_context_tokens(registry["rows"])
            or row["modality"] not in s.MODALITIES or registry["audit"][token]["state"] not in s.STATES):
        r.fail("Challenge must bind a known eligible registry original outside all gallery boxes")
    focal = s.union_boxes(obj["focal_readings"])
    regions = {part: p.region_box(obj["regions"].get(part)) for part in active_regions(region_policy)}
    return row, focal, regions


def active_regions(region_policy):
    return p.REGIONS if region_policy == "both" else ("caudal_posterior",)


def images(fd, row, box, regions, region_policy="both"):
    focal = p.read_focal(fd, row, box)
    crops = {part: p.crop_region(focal, regions[part]) if regions[part] is not None else None for part in active_regions(region_policy)}
    return {"focal": focal, **crops} if all(im is not None for im in crops.values()) else None


def features(model, views):
    result = {}
    for part, image in views.items():
        vector = d._dino_descriptor(model, image)
        if (not isinstance(vector, np.ndarray) or vector.shape != (h.FEATURES,)
                or not np.isfinite(vector).all() or abs(np.linalg.norm(vector.astype(np.float64))-1.) > 1e-4):
            r.fail("Invalid normalized region descriptor")
        result[part] = vector
    return result


def affinity(query, descriptor, method):
    if method in p.METHODS:
        return p.similarity(query, descriptor, method)
    if method not in CAUDAL_METHODS:
        r.fail("Unknown region comparison method")
    tail = float(np.dot(query["caudal_posterior"], descriptor["caudal_posterior"]))
    return tail if method == "dinov2_caudal_only" else .5 * p.similarity(query, descriptor, "dinov2_focal") + .5 * tail


def rank(query, rows, descriptors, method, top_k):
    best = {}
    for row, descriptor in zip(rows, descriptors):
        score = affinity(query, descriptor, method)
        if not np.isfinite(score):
            r.fail("Invalid region query affinity")
        label = row["taxon"]["name"]
        key = (-score, row["sha256"])
        if label not in best or key < best[label]:
            best[label] = key
    names = sorted(best, key=lambda label: (*best[label], label))[:top_k]
    return [{"taxon_name": label, "rank": "species",
             "role": "control_distractor" if label == s.CONTROL else "target_nominal"} for label in names]


def run(root, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, review_file, review_pin,
        weights, config, usage, top_k=4, region_policy="both", *, hold_file=None, hold_pin=None):
    if usage != r.USAGE or type(top_k) is not int or not 1 <= top_k <= q.MAX_K or region_policy not in POLICIES:
        r.fail("Explicit development usage and bounded candidate count required")
    if hold_file is None or not h._sha(hold_pin):
        r.fail("Current rights hold manifest and SHA-256 required")
    ancillary = [registry, boxes_file, regions_file, review_file, weights, config, hold_file]
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        # Bind the challenge digest from the exact review before any gallery
        # image inspection. The shared gate rejects a held digital identity
        # (including aliases), even if it was never boxed in the gallery.
        raw = v._private_read(fd, review_file, d.MAX_MANIFEST, "challenge region review")
        v._pin(raw, review_pin, "challenge region review")
        challenge = h._json(raw, "challenge region review")
        if not isinstance(challenge, dict) or not h._sha(challenge.get("original_sha256")):
            r.fail("Challenge original SHA-256 required")
        obj, rows, boxes, regions, counts = p.reviewed_regions(fd, registry, registry_pin, boxes_file, boxes_pin,
            regions_file, regions_pin, ancillary, hold_file=hold_file, hold_pin=hold_pin,
            query_pin=challenge["original_sha256"])
        query_row, query_box, query_regions = query_review(raw, obj, registry_pin, boxes, boxes_pin, regions_pin, region_policy)
        query_images = images(fd, query_row, query_box, query_regions, region_policy)
        selected, origin = q.filter_gallery(obj["rows"], rows, query_row["sha256"])
        labels = {row["taxon"]["name"] for row in selected}
        n_targets = len(labels & s.TARGETS)
        n_controls = sum(row["taxon"]["name"] == s.CONTROL for row in selected)
        enough = query_images is not None and n_targets >= 2 and n_controls >= 1
        result = {}
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            cfg = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
            v._pin(cfg, CONFIG_SHA256, "encoder config")
            data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
            h._validate_backbone_config_bytes(cfg)
            h._validate_backbone_weight_bytes(data)
            if enough:
                import torch
                d.configure_cpu_threads(torch)
                model = h.load_backbone_bytes(data, cfg)
                query_descriptor = features(model, query_images)
                descriptors = []
                for row in selected:
                    token = row["record_id"]
                    views = images(fd, row, boxes[token], regions[token], region_policy)
                    if views is None:
                        r.fail("Gallery region geometry changed")
                    descriptors.append(features(model, views))
                methods = p.METHODS if region_policy == "both" else CAUDAL_METHODS
                result = {method: rank(query_descriptor, selected, descriptors, method, top_k) for method in methods}
    return {"schema": RESULT_SCHEMA, "status": "abstain", "usage": r.USAGE, "rule": RULE if region_policy == "both" else CAUDAL_RULE,
            **({} if region_policy == "both" else {"region_policy": "caudal_only"}),
            "reason": ("unvalidated_nominal_suggestions" if enough else "query_region_unusable" if query_images is None
                       else "insufficient_target_or_control_support"),
            "model_eligible": False, "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "rights_certified": False, "unknown_rejection_validated": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin, "regions_sha256": regions_pin,
            "rights_hold_manifest_sha256": hold_pin,
            "query_origin": origin, "query_role": "challenge", "encoder": {"name": h.BACKBONE,
                        "revision": h.BACKBONE_REVISION, "weights_sha256": h.BACKBONE_SHA256,
                        "config_sha256": CONFIG_SHA256}, **counts,
            "regional_gallery_assets": len(rows), "excluded_related_gallery_assets": len(rows)-len(selected),
            "candidate_reference_assets": len(selected), "available_nominal_taxa": sorted(labels),
            "supported_target_taxa": n_targets, "control_reference_assets": n_controls, "comparisons": result}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid development region query arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "regions", "regions-sha256",
                 "query-review", "query-review-sha256", "backbone", "backbone-config", "holds", "holds-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--top-k", type=int, choices=range(1, q.MAX_K+1), default=4)
    parser.add_argument("--region-policy", choices=POLICIES, default="both")
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256, a.regions, a.regions_sha256,
                     a.query_review, a.query_review_sha256, a.backbone, a.backbone_config, a.usage, a.top_k, a.region_policy,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, ImportError, KeyError, Warning, SyntaxError):
        print("Region query blocked: invalid private challenge, gallery, pins, or local encoder.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
