"""Real, offline comparison of a hold-bound cache and uncached development query.

Uses the same previously reviewed bank16 query-selection rule. No labels,
vectors, raw photos, record identifiers, or similarity scores are emitted;
this is a functional replay, not an independent species benchmark.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch

from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_dual_query as dual
from finder_audit import source_photo_query as q
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

REGISTRY = "registry16.json"
REG = "4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6"
BOXES = "boxes-rights-hold-registry16.json"
BOX = "2705d15eedf2fc406aa9756a7f2e7f854f28eadd2ef69efde0b8410297c3201d"
HOLDS = "rights-hold-registry16.json"
HOLD = "31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839"


def no_network(*args, **kwargs):
    raise RuntimeError("Network forbidden during cache replay")


def run(root, cache, pin):
    models = ["model.safetensors", "dino-config.json", "bioclip.bin", "bioclip-config.json"]
    cache = dual.cache.cache_name(cache)
    ancillary = [REGISTRY, BOXES, HOLDS, cache, *models]
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct inputs required")
    with v._root_fd(root) as fd:
        registry = r.read_input(fd, REGISTRY, REG, r.REGISTRY)
        raw = v._private_read(fd, HOLDS, rights.MAX_JSON, "rights hold")
        v._pin(raw, HOLD, "rights hold")
        linked = rights.linked_digital_tokens(registry["rows"], rights.read_holds(raw, REG, registry["rows"]))
        forbidden = {row["sha256"] for row in registry["rows"] if row["record_id"] in linked}
        raw = v._private_read(fd, cache, dual.cache.MAX_CACHE, "gallery cache")
        v._pin(raw, pin, "gallery cache")
        cobj = h._json(raw, "gallery cache")
        if (len(registry["rows"]) != 85 or len(forbidden) != 1
                or cobj["rights_hold_manifest_sha256"] != HOLD or len(cobj["rows"]) != 14
                or any(row["original_sha256"] in forbidden for row in cobj["rows"])):
            r.fail("Unexpected frozen gallery metadata")
    scans = Counter()
    old_info, old_image = r.image_info, v._image

    def guarded_info(raw):
        scans["format_checks"] += 1
        if h._digest(raw) in forbidden:
            r.fail("Held format check")
        return old_info(raw)

    def guarded_image(raw, *args, **kwargs):
        scans["pixel_decodes"] += 1
        if h._digest(raw) in forbidden:
            r.fail("Held image decode")
        return old_image(raw, *args, **kwargs)

    with patch.object(r, "image_info", side_effect=guarded_info), \
            patch.object(v, "_image", side_effect=guarded_image), \
            patch.object(socket.socket, "connect", no_network), \
            patch.object(socket.socket, "connect_ex", no_network), \
            patch.object(socket, "create_connection", no_network):
        with v._root_fd(root) as fd:
            obj, gallery, boxes, _ = s.reviewed_gallery(
                fd, REGISTRY, REG, BOXES, BOX, ancillary, HOLDS, HOLD, require_context_holds=True)
            if len(gallery) != 14 or set(boxes) & linked:
                r.fail("Frozen gallery changed")
            chosen = None
            for row in sorted(gallery, key=lambda row: (row["sha256"], row["record_id"])):
                filtered, origin = q.filter_gallery(obj["rows"], gallery, row["sha256"])
                _, targets, controls = q.supported_gallery(filtered, obj["rows"])
                if targets >= q.MIN_TARGET_LABELS and controls and origin == "known_bytes_source_groups_excluded":
                    chosen = row
                    break
            if chosen is None:
                r.fail("Missing supported historical query")
        args = (root, REGISTRY, REG, BOXES, BOX, chosen["file"], chosen["sha256"], *models, r.USAGE)
        common = {"query_box": boxes[chosen["record_id"]], "copy_guard": "hash_geometry",
                  "holds_file": HOLDS, "holds_pin": HOLD}
        before = set(root.iterdir())
        started = time.monotonic()
        ordinary = dual.run(*args, **common)
        uncached_seconds = time.monotonic() - started
        started = time.monotonic()
        cached = dual.run(*args, **common, gallery_cache=cache, gallery_cache_sha256=pin)
        cached_seconds = time.monotonic() - started
        if (set(root.iterdir()) != before or ordinary != cached or cached["status"] != "abstain"
                or cached["confidence"] is not None or cached["identified_taxon"] is not None
                or cached["scientific_validation"] or cached["training_performed"]):
            r.fail("Inconsistent real cache replay")

    return {"schema": "finder-source-photo-cache-rights-replay-development-v1",
            "cache_pin_verified": True, "held_format_attempts": 0, "held_decode_attempts": 0,
            "format_checks": scans["format_checks"], "pixel_decodes": scans["pixel_decodes"],
            "cached_equals_uncached": True, "gallery_assets": len(gallery),
            "candidate_reference_assets": cached["candidate_reference_assets"],
            "nominal_lists_nonempty": all(bool(x) for x in cached["candidates"].values()),
            "reason": cached["reason"], "uncached_seconds": round(uncached_seconds, 3),
            "cached_seconds": round(cached_seconds, 3), "status": "abstain", "confidence": None,
            "independent_validation": False, "training_performed": False,
            "runtime_versions": cobj["runtime_versions"]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    p.add_argument("--gallery-cache", required=True)
    p.add_argument("--gallery-cache-sha256", required=True)
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.gallery_cache, a.gallery_cache_sha256)
    except (h.NasoFieldError, OSError, ValueError, TypeError, RuntimeError, KeyError, ImportError):
        print("Cache replay blocked: invalid inputs, runtime, or historical snapshot.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
