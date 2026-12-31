"""Frozen, same-source, previously-viewed development retrieval; never evaluation."""
import argparse
from collections import Counter
import json
import math
import sys
import socket
from unittest.mock import patch
from pathlib import Path

import numpy as np
from PIL import Image

from . import naso_field_head as h
from . import naso_field_views as v

SCHEMA = "finder-fish-dev-retrieval-v1"
CROP_RULE = "oriented_full_width_y_ceil17_floor85"
STATUS = "same_source_preexposed_development_retrieval_no_training_no_scientific_validation"
MAX_MANIFEST = 1024 * 1024
MAX_ROWS = 512
METHODS = ("shape", "color", "combined")
REGION_METHODS = ("three_regions_direct", "three_regions_reverse_max",
                  "cls_and_regions_equal_weight")
PATCH = 14
GRID = 16


def _private_text(value):
    return (isinstance(value, str) and 0 < len(value) <= 255
            and value.strip() == value and value.isprintable())


def manifest_rows(data):
    obj = h._json(data, "development manifest")
    if (set(obj) != {"schema", "usage", "exposure", "source_scope", "crop_rule",
                    "crop_reviewed_before_scores", "rows"}
            or obj["schema"] != SCHEMA or obj["usage"] != "development_only"
            or obj["exposure"] != "previously_viewed" or obj["source_scope"] != "same_source"
            or obj["crop_rule"] != CROP_RULE or obj["crop_reviewed_before_scores"] is not True
            or not isinstance(obj["rows"], list) or not 2 <= len(obj["rows"]) <= MAX_ROWS):
        raise h.NasoFieldError("Development-only manifest declarations required")
    fs, vouchers, hashes = set(), set(), set()
    rows = []
    for row in obj["rows"]:
        if (not isinstance(row, dict)
                or set(row) != {"file", "voucher", "label", "sha256", "bytes", "rectangles"}
                or not _private_text(row["voucher"]) or not _private_text(row["label"])
                or not h._sha(row["sha256"])
                or type(row["bytes"]) is not int or not 0 < row["bytes"] <= h.MAX_IMAGE_BYTES
                or not isinstance(row["rectangles"], list) or len(row["rectangles"]) > 100):
            raise h.NasoFieldError("Invalid development asset declaration")
        path = v._name(row["file"])
        if path in fs or row["voucher"] in vouchers or row["sha256"] in hashes:
            raise h.NasoFieldError("Development files/vouchers/digests must be unique")
        fs.add(path)
        vouchers.add(row["voucher"])
        hashes.add(row["sha256"])
        for box in row["rectangles"]:
            if (not isinstance(box, list) or len(box) != 5 or not _private_text(box[0])
                    or any(type(x) is not int for x in box[1:])
                    or not 0 <= box[1] <= box[3] or not 0 <= box[2] <= box[4]):
                raise h.NasoFieldError("Invalid metadata rectangle")
        rows.append(row)
    if not any(n > 1 for n in Counter(r["label"] for r in rows).values()):
        raise h.NasoFieldError("No query label has a gallery match")
    return rows


def crop_image(raw, row):
    if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
        raise h.NasoFieldError("Development original digest or size mismatch")
    im = v._image(raw)
    w, height = im.size
    top, bottom = math.ceil(.17 * height), math.floor(.85 * height)
    if bottom <= top:
        raise h.NasoFieldError("Empty development crop")
    # Rectangle coordinates are on the EXIF-oriented original, maxima inclusive.
    for _, x0, y0, x1, y1 in row["rectangles"]:
        if not (0 <= x0 <= x1 < w and 0 <= y0 <= y1 < height
                and (y1 < top or y0 >= bottom)):
            raise h.NasoFieldError("Crop may retain declared text or marker pixels")
    return im.crop((0, top, w, bottom))


def unit(a):
    n = np.linalg.norm(a)
    return a / n if n > 0 else a


def descriptors(crop):
    # Exact frozen development prototype, not tuned in response to results.
    a = np.asarray(crop.resize((128, 64), Image.Resampling.BILINEAR), dtype=np.float64) / 255
    gray = a @ np.array([.2126, .7152, .0722])
    dy, dx = np.gradient(gray)
    mag = np.hypot(dx, dy)
    ori = np.mod(np.arctan2(dy, dx), np.pi)
    bins = np.minimum((ori * 9 / np.pi).astype(int), 8)
    hist = []
    for yy in range(4):
        for xx in range(8):
            sl = (slice(yy * 16, (yy + 1) * 16), slice(xx * 16, (xx + 1) * 16))
            hist.extend(unit(np.bincount(bins[sl].ravel(), weights=mag[sl].ravel(), minlength=9)))
    shape = unit(np.array(hist))
    rgb = unit(np.concatenate([np.sqrt(np.histogram(a[:, :, k], bins=8, range=(0, 1))[0]
                                      / a.shape[0] / a.shape[1]) for k in range(3)]))
    return {"shape": shape, "color": rgb, "combined": np.concatenate((shape, rgb)) / np.sqrt(2)}


def _similarity(a, b, method):
    if method not in REGION_METHODS:
        return float(np.dot(a[method], b[method]))
    regions_a, regions_b = a["_regions"], b["_regions"]
    direct = float(np.sum(regions_a * regions_b, axis=1).mean())
    if method == "three_regions_direct":
        return direct
    reverse = float(np.sum(regions_a * regions_b[::-1], axis=1).mean())
    invariant = max(direct, reverse)
    if method == "three_regions_reverse_max":
        return invariant
    return .5 * float(np.dot(a["dinov2_frozen"], b["dinov2_frozen"])) + .5 * invariant


def aggregate(rows, features, methods=METHODS):
    counts = Counter(r["label"] for r in rows)
    queries = [i for i, r in enumerate(rows) if counts[r["label"]] >= 2]
    methods_out = {}
    for method in methods:
        correct = Counter()
        label_totals = Counter()
        for i in queries:
            others = [j for j in range(len(rows)) if rows[i]["voucher"] != rows[j]["voucher"]]
            ranked = sorted(others, key=lambda j: (-_similarity(features[i], features[j], method), rows[j]["sha256"]))
            label = rows[i]["label"]
            label_totals[label] += 1
            correct[label] += int(rows[ranked[0]]["label"] == label)
        n = len(queries)
        hits = sum(correct.values())
        methods_out[method] = {"hits": hits, "n": n, "micro": hits / n,
                               "macro": sum(correct[k] / label_totals[k] for k in label_totals)
                                        / len(label_totals)}
    return {"schema_version": 1, "status": STATUS, "source_scope": "same_source_declared",
            "usage": "development_only", "exposure": "previously_viewed_declared",
            "model_eligible": False, "scientific_validation": False, "confidence": None,
            "training_performed": False, "independence_certified": False,
            "vouchers": len(rows), "nominal_labels": len(counts),
            "query_labels": len({rows[i]["label"] for i in queries}), "queries": len(queries),
            "gallery_size_per_query": len(rows) - 1,
            "uniform_gallery_expected": sum((counts[rows[i]["label"]] - 1) / (len(rows) - 1)
                                            for i in queries) / len(queries),
            "method": methods_out}


def _network_blocked(*args, **kwargs):
    raise RuntimeError("Network disabled during frozen encoder operation")


def configure_cpu_threads(torch):
    """Enforce the existing one-thread CPU policy idempotently.

    PyTorch allows setting inter-op threads only once, before parallel work
    starts. A repeated offline query may reuse an already compliant runtime.
    If the existing process cannot establish that policy, fail instead of
    silently accepting a different thread configuration.
    """
    try:
        if torch.get_num_threads() != 1:
            torch.set_num_threads(1)
        if torch.get_num_interop_threads() != 1:
            torch.set_num_interop_threads(1)
        if torch.get_num_threads() != 1 or torch.get_num_interop_threads() != 1:
            raise h.NasoFieldError("Exact single-thread CPU runtime required")
    except RuntimeError as exc:
        raise h.NasoFieldError("Exact single-thread CPU runtime unavailable") from exc


def _load_dino(fd, weights, config):
    config_data = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
    data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
    h._validate_backbone_config_bytes(config_data)
    h._validate_backbone_weight_bytes(data)
    import torch
    configure_cpu_threads(torch)
    return h.load_backbone_bytes(data, config_data)


def _dino_descriptor(model, crop):
    z = h.encode_image_bytes(model, v._png(crop))
    if z.shape != (h.FEATURES,) or not np.isfinite(z).all() or np.linalg.norm(z) <= 0:
        raise h.NasoFieldError("Invalid frozen development descriptor")
    return unit(z)


def _checked_unit(a):
    norm = np.linalg.norm(a)
    if not np.isfinite(a).all() or not np.isfinite(norm) or norm <= 0:
        raise h.NasoFieldError("Invalid frozen development descriptor")
    return a / norm


def _region_descriptors(tokens, crop_size):
    """Reduce the fixed token grid by horizontal position, not anatomy."""
    if (tokens.shape != (1, 1 + GRID * GRID, h.FEATURES)
            or tokens.dtype != np.float32 or not np.isfinite(tokens).all()):
        raise h.NasoFieldError("Invalid frozen development token grid")
    left, top, nw, nh = h._letterbox_rect(crop_size)
    patch_tokens = tokens[0, 1:].reshape(GRID, GRID, h.FEATURES)
    regions = [[], [], []]
    for yy in range(GRID):
        y = (yy + .5) * PATCH
        if not top <= y < top + nh:
            continue
        for xx in range(GRID):
            x = (xx + .5) * PATCH
            if left <= x < left + nw:
                region = min(2, int((x - left) / nw * 3))
                regions[region].append(patch_tokens[yy, xx])
    if not all(regions):
        raise h.NasoFieldError("Empty development token region")
    return (_checked_unit(tokens[0, 0]),
            np.stack([_checked_unit(np.mean(z, axis=0)) for z in regions]))


def _dino_region_descriptor(model, crop):
    pixels = h.preprocess_image_bytes(v._png(crop))
    return _region_descriptors(h._encode_tokens(model, pixels), crop.size)


def run(root, manifest, pin, weights=None, config=None, experimental_regions=False):
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, manifest, MAX_MANIFEST, "development manifest")
        v._pin(raw, pin, "development manifest")
        rows = manifest_rows(raw)
        if (weights is None) != (config is None):
            raise h.NasoFieldError("Both pinned local encoder files required")
        if type(experimental_regions) is not bool or (experimental_regions and weights is None):
            raise h.NasoFieldError("Experimental regions require both pinned local encoder files")
        ancillary = [manifest] if weights is None else [manifest, v._name(weights), v._name(config)]
        if len(set(ancillary)) != len(ancillary) or set(ancillary) & {r["file"] for r in rows}:
            raise h.NasoFieldError("Ancillary and image files must be distinct")
        features = []
        # Explicitly prohibit Python socket connections while frozen encoder
        # executes, in addition to its local byte-only loader.
        with patch.object(socket.socket, "connect", _network_blocked), patch.object(socket, "create_connection", _network_blocked):
            model = None if weights is None else _load_dino(fd, weights, config)
            for row in rows:
                raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development image")
                crop = crop_image(raw, row)
                f = descriptors(crop)
                if experimental_regions:
                    f["dinov2_frozen"], f["_regions"] = _dino_region_descriptor(model, crop)
                elif model is not None:
                    f["dinov2_frozen"] = _dino_descriptor(model, crop)
                features.append(f)
    methods = METHODS if weights is None else (*METHODS, "dinov2_frozen")
    if experimental_regions:
        methods = (*methods, *REGION_METHODS)
    result = aggregate(rows, features, methods)
    if experimental_regions:
        result["experimental_regions"] = {"status": "development_only_position_regions",
                                          "horizontal_regions": 3, "patch_size": PATCH,
                                          "grid": [GRID, GRID]}
    if weights is not None:
        result["encoder"] = {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                             "feature_dimension": h.FEATURES, "frozen": True}
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    p.add_argument("--manifest", required=True, help="simple basename in owner-only private root")
    p.add_argument("--manifest-sha256", required=True, help="SHA-256 pin fixed before scores")
    p.add_argument("--backbone", help="optional exact pinned DINOv2 safetensors basename")
    p.add_argument("--backbone-config", help="optional exact pinned DINOv2 config basename")
    p.add_argument("--experimental-regions", action="store_true",
                   help="development-only horizontal DINOv2 token regions; requires both pinned files")
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.manifest, a.manifest_sha256, a.backbone, a.backbone_config, a.experimental_regions)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, ImportError):
        print("Development retrieval blocked: invalid declarations, private paths, hashes or crop.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
