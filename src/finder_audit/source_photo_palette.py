"""Fixed color-only anatomical retrieval comparison, development only."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_parts as p
from . import source_photo_registry as r
from . import source_photo_retrieval as s

HSV_BINS = (12, 4, 4)
CHROMA_BINS = 12
CHROMA_ZERO = CHROMA_BINS ** 2
TILE_ROWS = 128
RULE = "rgb8_hsv12x4x4_chroma12x12_zero_l1_bhattacharyya_v1"
METHODS = {
    "hsv_focal": ("hsv", "focal"),
    "hsv_regions_equal": ("hsv", "regions"),
    "rgb_chromaticity_focal": ("rgb_chromaticity", "focal"),
    "rgb_chromaticity_regions_equal": ("rgb_chromaticity", "regions"),
}


def histograms(image):
    """All opaque RGB pixels, no resizing, fixed joint bins and L1 normalization."""
    w, height = image.size
    if image.mode != "RGB" or not 0 < w * height <= h.MAX_IMAGE_PIXELS:
        r.fail("Bounded opaque RGB crop required")
    hsv_counts = np.zeros(np.prod(HSV_BINS), dtype=np.int64)
    chroma_counts = np.zeros(CHROMA_ZERO + 1, dtype=np.int64)
    # Bounded working arrays; every pixel is included exactly once.
    for top in range(0, height, TILE_ROWS):
        tile = image.crop((0, top, w, min(top + TILE_ROWS, height)))
        hsv = np.asarray(tile.convert("HSV"), dtype=np.uint16)
        hi = hsv[:, :, 0] * HSV_BINS[0] // 256
        si = hsv[:, :, 1] * HSV_BINS[1] // 256
        vi = hsv[:, :, 2] * HSV_BINS[2] // 256
        ids = (hi * HSV_BINS[1] + si) * HSV_BINS[2] + vi
        hsv_counts += np.bincount(ids.ravel(), minlength=hsv_counts.size)
        rgb = np.asarray(tile, dtype=np.uint16)
        total = rgb.sum(axis=2, dtype=np.uint16)
        denom = np.maximum(total, 1)
        red = np.minimum(rgb[:, :, 0] * CHROMA_BINS // denom, CHROMA_BINS - 1)
        green = np.minimum(rgb[:, :, 1] * CHROMA_BINS // denom, CHROMA_BINS - 1)
        ids = np.where(total == 0, CHROMA_ZERO, red * CHROMA_BINS + green)
        chroma_counts += np.bincount(ids.ravel(), minlength=chroma_counts.size)
    if hsv_counts.sum() != w * height or chroma_counts.sum() != w * height:
        r.fail("Invalid fixed color histogram")
    return {"hsv": hsv_counts.astype(np.float64) / (w * height),
            "rgb_chromaticity": chroma_counts.astype(np.float64) / (w * height)}


def affinity(a, b):
    """Bhattacharyya coefficient for L1-normalized, nonnegative histograms."""
    result = float(np.dot(np.sqrt(a), np.sqrt(b)))
    if not np.isfinite(result):
        r.fail("Invalid color affinity")
    return result


def similarity(a, b, method):
    family, view = METHODS[method]
    if view == "focal":
        return affinity(a["focal"][family], b["focal"][family])
    # Equal weights over the SAME candidate's two anatomical regions.
    return .5 * sum(affinity(a[region][family], b[region][family]) for region in p.REGIONS)


def run(root, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, usage, *, hold_file, hold_pin):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    if hold_file is None or hold_pin is None:
        r.fail("Current rights hold manifest and pin required")
    ancillary = [registry, boxes_file, regions_file, hold_file]
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        obj, rows, boxes, regions, counts = p.reviewed_regions(
            fd, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, ancillary,
            hold_file=hold_file, hold_pin=hold_pin)
        supported, no_match, no_contrast = p.query_support(rows, obj["rows"])
        labels = len({rows[i]["taxon"]["name"] for i, _ in supported})
        enough = labels >= 2 and bool(supported)
        result = {}
        if enough:
            features = []
            for row in rows:
                token = row["record_id"]
                focal = p.read_focal(fd, row, boxes[token])
                feat = {"focal": histograms(focal)}
                for region in p.REGIONS:
                    image = p.crop_region(focal, regions[token][region])
                    if image is None:
                        r.fail("Region pixel floor changed")
                    feat[region] = histograms(image)
                features.append(feat)
            result = p.compare(rows, features, supported, methods=METHODS, similarity_fn=similarity)
    target_count = sum(row["taxon"]["name"] in s.TARGETS for row in rows)
    return {"schema": "finder-source-photo-palette-comparison-v1",
            "status": "development_nominal_comparison" if enough else "abstain",
            "reason": "previously_viewed_not_independent" if enough else "insufficient_common_support",
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "biological_colour_confirmation": False, "descriptor_rule": RULE,
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "rights_hold_manifest_sha256": hold_pin, "regions_sha256": regions_pin,
            "comparison_rule": s.COMPARISON_RULE, **counts, "common_target_assets": target_count, "common_control_assets": len(rows)-target_count,
            "supported_target_taxa": labels, "supported_queries": len(supported),
            "unsupported_queries": target_count-len(supported), "queries_without_nominal_match": no_match,
            "queries_without_contrast": no_contrast, "comparisons": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "regions", "regions-sha256", "holds", "holds-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.regions, a.regions_sha256, a.usage,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            KeyError, Warning, SyntaxError, MemoryError):
        print("Palette development comparison blocked: invalid private inputs, pins, or regions.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
