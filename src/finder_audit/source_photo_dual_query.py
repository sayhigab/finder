"""Two frozen nominal reference lists for a private query; always abstains."""
import argparse
import json
from pathlib import Path
from pickle import UnpicklingError
import socket
import sys
from unittest.mock import patch

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_bioclip as b
from . import source_photo_gallery_cache as cache
from . import source_photo_query as q
from . import source_photo_query_copy_guard as guard
from . import source_photo_registry as r
from . import source_photo_retrieval as s


def rank_encoder(fd, query_image, query_crop, rows, boxes, top_k, encode, cached_features=None):
    # Exactly the same whole/crop rule as the single-encoder query. Each
    # candidate is ranked by one encoder only; scores never leave this function.
    query = {"whole": encode(query_image)}
    if query_crop is not None:
        query["crop"] = encode(query_crop)
    if cached_features is not None:
        if len(cached_features) != len(rows):
            r.fail("Incomplete cached gallery selection")
        return q.rank_nominal(query, rows, cached_features, top_k)
    features = []
    for row in rows:
        raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
        if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
            r.fail("Development original bytes mismatch")
        im = v._image(raw)
        approved = s.crop_image(im, boxes[row["record_id"]])
        feat = {"whole": encode(im)}
        if query_crop is not None:
            feat["crop"] = encode(approved)
        features.append(feat)
    return q.rank_nominal(query, rows, features, top_k)


def agreement(dino, bio):
    if not dino or not bio:
        return {"status": "not_applicable", "shared_nominal_candidates_count": None}
    labels_dino = [x["taxon_name"] for x in dino]
    labels_bio = [x["taxon_name"] for x in bio]
    return {"status": "top_nominal_same" if labels_dino[0] == labels_bio[0] else "top_nominal_different",
            "shared_nominal_candidates_count": len(set(labels_dino) & set(labels_bio))}


def run(root, registry, registry_pin, boxes_file, boxes_pin, query_file, query_pin,
        dino_weights, dino_config, bio_weights, bio_config, usage, top_k=3, query_box=None,
        gallery_cache=None, gallery_cache_sha256=None, copy_guard="off", input_bytes=None,
        holds_file=None, holds_pin=None):
    if usage != r.USAGE or type(top_k) is not int or not 1 <= top_k <= q.MAX_K:
        r.fail("Explicit development usage and bounded candidate count required")
    if (gallery_cache is None) != (gallery_cache_sha256 is None):
        r.fail("Both gallery cache and independent pin required")
    if (holds_file is None) != (holds_pin is None):
        r.fail("Both rights hold manifest and independent pin required")
    ancillary = [registry, boxes_file, dino_weights, dino_config, bio_weights, bio_config]
    if holds_file is not None:
        ancillary.append(holds_file)
    if gallery_cache is not None:
        ancillary.append(cache.cache_name(gallery_cache))
    if len(set(ancillary)) != len(ancillary) or query_file in ancillary:
        r.fail("Distinct ancillary files required")
    with v._root_fd(root) as fd:
        raw, query_pin = q.query_input(fd, query_file, query_pin, input_bytes)
        obj, gallery, boxes, _ = s.reviewed_gallery(
            fd, registry, registry_pin, boxes_file, boxes_pin, ancillary,
            holds_file, holds_pin, query_pin=query_pin)
        cached = None if gallery_cache is None else cache.load_cache(
            fd, gallery_cache, gallery_cache_sha256, registry_pin, boxes_pin, gallery, boxes, holds_pin)
        query_image = v._image(raw)
        crop = q.query_crop(query_image, query_box)
        filtered, origin = q.filter_gallery(obj["rows"], gallery, query_pin)
        selected, n_targets, n_controls = q.supported_gallery(filtered, obj["rows"])
        copy_screen = guard.screen(fd, query_image, selected, copy_guard)
        context_screen = guard.screen_context(fd, query_image, obj, copy_guard, holds_file, holds_pin, registry_pin,
                                              gallery_rows=selected)
        blocked_copy = (copy_screen["status"] == "review_required" or
                        context_screen is not None and context_screen["status"] == "review_required")
        enough = n_targets >= q.MIN_TARGET_LABELS and not blocked_copy
        candidates = {"dinov2_frozen": [], "bioclip_frozen": []}
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            # Verify BOTH exact artifact pairs even if the gallery is small.
            # No import or decoding of a model until both pin checks succeed.
            bio_data, bio_cfg, weight_data, config_data = cache.pinned_models(
                fd, dino_weights, dino_config, bio_weights, bio_config)
            if enough:
                torch, open_clip = b.runtime()
                # Serial allocation avoids retaining two full models. BioCLIP
                # uses its restricted weights-only tensor loader.
                model, transform = b.load_bioclip(torch, open_clip, bio_data, bio_cfg)
                del bio_data, bio_cfg
                candidates["bioclip_frozen"] = rank_encoder(
                    fd, query_image, crop, selected, boxes, top_k,
                    lambda image: b.descriptor(torch, model, transform, image),
                    None if cached is None else [cached[row["record_id"]]["bioclip_frozen"] for row in selected])
                del model, transform
                model = h.load_backbone_bytes(weight_data, config_data)
                del weight_data, config_data
                candidates["dinov2_frozen"] = rank_encoder(
                    fd, query_image, crop, selected, boxes, top_k,
                    lambda image: d._dino_descriptor(model, image),
                    None if cached is None else [cached[row["record_id"]]["dinov2_frozen"] for row in selected])
                del model
    return {"schema": "finder-source-photo-dual-query-v1", "status": "abstain",
            "reason": ("digital_copy_candidate_review_required" if blocked_copy else
                       "unknown_rejection_not_validated" if enough else "insufficient_gallery_support"),
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "unknown_rejection_validated": False, "supported_taxonomic_rank": None,
            "identified_taxon": None, "pretraining_overlap": "unknown_not_certified",
            "origin": origin, "view_rule": "whole_only" if crop is None else "whole_and_manual_crop_equal_weight",
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            **({} if holds_pin is None else {"rights_hold_manifest_sha256": holds_pin}),
            "encoders": {
                "dinov2_frozen": {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                                  "weights_sha256": h.BACKBONE_SHA256, "config_sha256": q.CONFIG_SHA256},
                "bioclip_frozen": {"name": b.BIOCLIP, "revision": b.REVISION,
                                   "weights_sha256": b.WEIGHTS_SHA256, "config_sha256": b.CONFIG_SHA256,
                                   "weights_bytes": b.WEIGHTS_BYTES, "torch_version": b.TORCH_VERSION,
                                   "openclip_version": b.OPENCLIP_VERSION, "torchvision_version": b.VISION_VERSION}},
            "reviewed_gallery_assets": len(gallery), "excluded_gallery_assets": len(gallery)-len(filtered),
            "supported_target_taxa": n_targets, "control_reference_assets": n_controls,
            "control_missing": not bool(n_controls),
            "candidate_reference_assets": 0 if blocked_copy else len(selected),
            "copy_screen": copy_screen,
            **({} if context_screen is None else {"context_copy_screen": context_screen}),
            "candidates": candidates,
            "agreement": agreement(candidates["dinov2_frozen"], candidates["bioclip_frozen"])}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256",
                 "dino-weights", "dino-config", "bioclip-weights", "bioclip-config"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--top-k", type=int, choices=range(1, q.MAX_K+1), default=3)
    parser.add_argument("--query-box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    parser.add_argument("--gallery-cache")
    parser.add_argument("--gallery-cache-sha256")
    parser.add_argument("--holds", help="Current rights hold manifest; required for contextual or disputed sources")
    parser.add_argument("--holds-sha256")
    q.add_query_arguments(parser)
    a = parser.parse_args(argv)
    try:
        raw, copy_guard = q.query_arguments(parser, a)
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.query, a.query_sha256, a.dino_weights, a.dino_config, a.bioclip_weights,
                     a.bioclip_config, a.usage, a.top_k, a.query_box, a.gallery_cache, a.gallery_cache_sha256, copy_guard, raw,
                     a.holds, a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Dual development query blocked: invalid private inputs, pins, crop, or exact local CPU encoders.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
