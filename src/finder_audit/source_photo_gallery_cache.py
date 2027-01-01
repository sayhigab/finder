"""Private immutable float32 gallery descriptors for frozen development encoders."""
import argparse
import importlib.metadata
import json
from pathlib import Path
from pickle import UnpicklingError
import platform
import re
import socket
import sys
from unittest.mock import patch

import numpy as np
from PIL import __version__ as PIL_VERSION

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_bioclip as b
from . import source_photo_query as q
from . import source_photo_registry as r
from . import source_photo_retrieval as s

SCHEMA = "finder-source-photo-gallery-cache-v1"
RULE = "frozen_gallery_whole_and_reviewed_crop_float32_json_v1"
MAX_CACHE = 32 * 1024 * 1024
NORM_TOLERANCE = 1e-4
MODELS = ("dinov2_frozen", "bioclip_frozen")
VIEWS = ("whole", "crop")
RESERVED = re.compile(r"(?:^|[-_.])(?:query|validation|val|calibration|cal|test|heldout|holdout|reserved)(?:$|[-_.])",
                      re.IGNORECASE)


def cache_name(name):
    name = v._name(name)
    if RESERVED.search(name):
        r.fail("Cache must be a development gallery artifact, not a query or reserved split")
    return name


def versions():
    # No optional-model import during preflight. The existing runtime loader
    # independently checks the exact required CPU Torch/OpenCLIP versions.
    result = {"python": platform.python_version(), "numpy": np.__version__, "pillow": PIL_VERSION}
    for package in ("torch", "torchvision", "open_clip_torch", "transformers", "safetensors"):
        result[package] = importlib.metadata.version(package)
    if (result["torch"] != b.TORCH_VERSION or result["torchvision"] != b.VISION_VERSION
            or result["open_clip_torch"] != b.OPENCLIP_VERSION):
        r.fail("Exact local CPU gallery runtime required")
    return result


def dimensions():
    return {"dinov2_frozen": h.FEATURES, "bioclip_frozen": b.FEATURES}


def metadata(registry_pin, boxes_pin, runtime_versions, holds_pin=None):
    return {"schema": SCHEMA, "usage": r.USAGE, "exposure": "previously_viewed",
            "rule": RULE, "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "focal_crop_rule": s.RULE, "runtime_versions": runtime_versions,
            **({} if holds_pin is None else {"rights_hold_manifest_sha256": holds_pin}),
            "encoders": {
                "dinov2_frozen": {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                                  "weights_sha256": h.BACKBONE_SHA256, "config_sha256": q.CONFIG_SHA256,
                                  "weights_bytes": h.BACKBONE_BYTES, "feature_dimension": h.FEATURES,
                                  "preprocess": h.PREPROCESS},
                "bioclip_frozen": {"name": b.BIOCLIP, "revision": b.REVISION,
                                   "weights_sha256": b.WEIGHTS_SHA256, "config_sha256": b.CONFIG_SHA256,
                                   "weights_bytes": b.WEIGHTS_BYTES, "feature_dimension": b.FEATURES,
                                   "preprocess": "openclip_image_transform_eval_224_shortest_bicubic_v1"}}}


def pinned_models(fd, dino_weights, dino_config, bio_weights, bio_config):
    bio_data, bio_cfg = b.pinned_inputs(fd, bio_weights, bio_config)
    config_data = v._private_read(fd, dino_config, h.MAX_CONFIG, "DINO config")
    v._pin(config_data, q.CONFIG_SHA256, "DINO config")
    weight_data = v._private_read(fd, dino_weights, h.BACKBONE_BYTES, "DINO weights")
    h._validate_backbone_config_bytes(config_data)
    h._validate_backbone_weight_bytes(weight_data)
    return bio_data, bio_cfg, weight_data, config_data


def valid_vector(vector, method):
    size = dimensions()[method]
    if (not isinstance(vector, np.ndarray) or vector.dtype != np.float32
            or vector.shape != (size,) or not np.isfinite(vector).all()):
        r.fail("Invalid exact float32 gallery vector")
    norm = np.linalg.norm(vector.astype(np.float64))
    if not np.isfinite(norm) or abs(float(norm)-1.) > NORM_TOLERANCE:
        r.fail("Invalid normalized gallery vector")
    return vector


def decode_vector(values, method):
    # JSON decimals must be exact representations of IEEE float32 values.
    # Never silently round a higher precision, truncated or quantized number.
    if (not isinstance(values, list) or len(values) != dimensions()[method]
            or any(type(value) is not float or not np.isfinite(value) or abs(value) > 1.0001
                   for value in values)):
        r.fail("Malformed gallery vector")
    vector = np.asarray(values, dtype=np.float32)
    if any(float(converted) != source for converted, source in zip(vector, values)):
        r.fail("Gallery vector is not exact float32")
    return valid_vector(vector, method)


def encode_rows(rows, boxes, features):
    if len(rows) != len(features) or len(rows) > s.MAX_BOX_ROWS:
        r.fail("Incomplete gallery vectors")
    result = []
    for row, feat in zip(rows, features):
        result.append({"record_id": row["record_id"], "original_sha256": row["sha256"],
                       "original_bytes": row["bytes"],
                       "focal_box": list(boxes[row["record_id"]]),
                       "vectors": {method: {view: valid_vector(feat[view][method], method).tolist()
                                             for view in VIEWS} for method in MODELS}})
    return result


def parse_cache(raw, pin, registry_pin, boxes_pin, runtime_versions, rows, boxes, holds_pin=None):
    v._pin(raw, pin, "gallery cache")
    obj = h._json(raw, "gallery cache")
    expected = metadata(registry_pin, boxes_pin, runtime_versions, holds_pin)
    r.keys(obj, (*expected, "rows"))
    if h._canonical({k: obj[k] for k in expected}) != h._canonical(expected):
        r.fail("Gallery cache binding mismatch")
    entries = obj["rows"]
    if not isinstance(entries, list) or len(entries) != len(rows) or len(entries) > s.MAX_BOX_ROWS:
        r.fail("Gallery cache population mismatch")
    data = {}
    # The declared reviewed gallery is already deterministically sorted by
    # record ID. Require exact one-to-one row order as well as row identity.
    for entry, row in zip(entries, rows):
        r.keys(entry, ("record_id", "original_sha256", "original_bytes", "focal_box", "vectors"))
        token = entry["record_id"]
        if (token != row["record_id"] or token in data or entry["original_sha256"] != row["sha256"]
                or type(entry["original_bytes"]) is not int or entry["original_bytes"] != row["bytes"]
                or not isinstance(entry["focal_box"], list)
                or any(type(value) is not int for value in entry["focal_box"])
                or entry["focal_box"] != list(boxes[token])):
            r.fail("Gallery cache original identity mismatch")
        vectors = entry["vectors"]
        r.keys(vectors, MODELS)
        for method in MODELS:
            r.keys(vectors[method], VIEWS)
        data[token] = {method: {view: decode_vector(vectors[method][view], method) for view in VIEWS}
                       for method in MODELS}
    return data


def verify_crops(fd, rows, boxes):
    # Recheck current original bytes and the actual RGB/EXIF/pixel-floor
    # crop contract, not merely the metadata or stored descriptor.
    for row in rows:
        raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
        if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
            r.fail("Development original bytes mismatch")
        s.crop_image(v._image(raw), boxes[row["record_id"]])


def load_cache(fd, name, pin, registry_pin, boxes_pin, rows, boxes, holds_pin=None):
    raw = v._private_read(fd, cache_name(name), MAX_CACHE, "gallery cache")
    # Validate the externally supplied cache hash before runtime preflight.
    v._pin(raw, pin, "gallery cache")
    data = parse_cache(raw, pin, registry_pin, boxes_pin, versions(), rows, boxes, holds_pin)
    verify_crops(fd, rows, boxes)
    return data


def build(root, registry, registry_pin, boxes_file, boxes_pin, dino_weights, dino_config,
          bio_weights, bio_config, output, usage, holds_file=None, holds_pin=None):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    if (holds_file is None) != (holds_pin is None):
        r.fail("Both rights hold manifest and independent pin required")
    output = cache_name(output)
    ancillary = [registry, boxes_file, dino_weights, dino_config, bio_weights, bio_config, output]
    if holds_file is not None:
        ancillary.append(holds_file)
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        if v._exists_at(fd, output):
            r.fail("Gallery cache output already exists")
        _, rows, boxes, eligible = s.reviewed_gallery(
            fd, registry, registry_pin, boxes_file, boxes_pin, ancillary,
            holds_file, holds_pin, require_context_holds=True)
        # Fail before loading either model if any selected reference violates
        # geometry/opacity/bytes, even when it would later lack query support.
        verify_crops(fd, rows, boxes)
        runtime_versions = versions()
        features = [{view: {} for view in VIEWS} for _ in rows]
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            bio_data, bio_cfg, weight_data, config_data = pinned_models(
                fd, dino_weights, dino_config, bio_weights, bio_config)
            if rows:
                torch, open_clip = b.runtime()
                model, transform = b.load_bioclip(torch, open_clip, bio_data, bio_cfg)
                del bio_data, bio_cfg
                b.extract(fd, rows, boxes, features, "bioclip_frozen",
                          lambda image: b.descriptor(torch, model, transform, image))
                del model, transform
                model = h.load_backbone_bytes(weight_data, config_data)
                del weight_data, config_data
                b.extract(fd, rows, boxes, features, "dinov2_frozen",
                          lambda image: d._dino_descriptor(model, image))
                del model
        obj = {**metadata(registry_pin, boxes_pin, runtime_versions, holds_pin), "rows": encode_rows(rows, boxes, features)}
        raw = (h._canonical(obj) + "\n").encode("utf-8")
        if len(raw) > MAX_CACHE:
            r.fail("Gallery cache exceeds bound")
        pin = h._digest(raw)
        parse_cache(raw, pin, registry_pin, boxes_pin, runtime_versions, rows, boxes, holds_pin)
        r.output_file(fd, output, raw)  # exclusive atomic publication within private root
        if v._private_read(fd, output, MAX_CACHE, "new gallery cache") != raw:
            r.fail("Gallery cache readback mismatch")
    return {"schema": "finder-source-photo-gallery-cache-aggregate-v1",
            "status": "development_gallery_cache_only", "usage": r.USAGE,
            "cache_sha256": pin, "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "cached_reference_assets": len(rows), "assets_without_box_review": eligible-len(rows),
            **({} if holds_pin is None else {"rights_hold_manifest_sha256": holds_pin}),
            "model_eligible": False, "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "confidence": None}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "dino-weights", "dino-config",
                 "bioclip-weights", "bioclip-config", "output"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--holds", help="Current rights hold manifest; required for contextual or disputed sources")
    parser.add_argument("--holds-sha256")
    a = parser.parse_args(argv)
    try:
        result = build(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                       a.dino_weights, a.dino_config, a.bioclip_weights, a.bioclip_config, a.output, a.usage, a.holds, a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, ImportError,
            KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Gallery cache blocked: invalid private inputs, pins, vectors, or exact local CPU encoders.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
