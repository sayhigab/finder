"""Offline frozen BioCLIP nominal reference retrieval; development only, never validation."""
import argparse
from collections import OrderedDict
import io
import json
from pathlib import Path
from pickle import UnpicklingError
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from .source_photo_query import CONFIG_SHA256 as DINO_CONFIG_SHA256

BIOCLIP = "imageomics/bioclip"
REVISION = "ce901ab3c6a913f9e9ef94ce6d27761069f4f01c"
WEIGHTS_SHA256 = "e380384f0c30d425d8c6c40f24471f9dd497fbdfa734a89c461a94aee95f0ef4"
WEIGHTS_BYTES = 598_599_013
CONFIG_SHA256 = "86d418d7046fa9212ab70eb7cb3deeef02be46f39d7948bad5dc7649f8277208"
TORCH_VERSION = "2.6.0+cpu"
OPENCLIP_VERSION = "2.32.0"
VISION_VERSION = "0.21.0+cpu"
FEATURES = 512


def pinned_inputs(fd, weights, config):
    config_data = v._private_read(fd, config, h.MAX_CONFIG, "BioCLIP config")
    v._pin(config_data, CONFIG_SHA256, "BioCLIP config")
    data = v._private_read(fd, weights, WEIGHTS_BYTES, "BioCLIP weights")
    if len(data) != WEIGHTS_BYTES:
        r.fail("BioCLIP weights length mismatch")
    v._pin(data, WEIGHTS_SHA256, "BioCLIP weights")
    return data, h._json(config_data, "BioCLIP config")


def runtime():
    import torch
    import open_clip
    import torchvision
    if (torch.__version__ != TORCH_VERSION or torch.version.cuda is not None
            or torch.version.hip is not None or open_clip.__version__ != OPENCLIP_VERSION
            or torchvision.__version__ != VISION_VERSION):
        r.fail("Exact local CPU BioCLIP runtime required")
    d.configure_cpu_threads(torch)
    return torch, open_clip


def restricted_state(torch, data):
    # Exact bytes were verified before reaching the deserializer. PyTorch
    # imports may register optional globals; this standalone CLI never uses
    # any such additions, and never retries with unrestricted pickle loading.
    torch.serialization.clear_safe_globals()
    if torch.serialization.get_safe_globals():
        r.fail("BioCLIP custom globals forbidden")
    with io.BytesIO(data) as stream:
        if (torch.serialization.get_unsafe_globals_in_checkpoint(stream) != []
                or torch.serialization.get_safe_globals()):
            r.fail("Unexpected globals in BioCLIP checkpoint")
        stream.seek(0)
        state = torch.load(stream, weights_only=True, map_location="cpu")
    if (type(state) not in (dict, OrderedDict) or not state
            or any(type(key) is not str or not key or type(value) is not torch.Tensor
                   or value.device.type != "cpu" for key, value in state.items())):
        r.fail("BioCLIP checkpoint must be a plain CPU tensor state dictionary")
    return state


def load_bioclip(torch, open_clip, data, cfg):
    state = restricted_state(torch, data)
    model = open_clip.CLIP(**cfg["model_cfg"]).cpu().float()
    model.load_state_dict(state, strict=True)
    del state
    model.requires_grad_(False)
    model.eval()
    transform = open_clip.image_transform(
        cfg["model_cfg"]["vision_cfg"]["image_size"], is_train=False,
        mean=tuple(cfg["preprocess_cfg"]["mean"]), std=tuple(cfg["preprocess_cfg"]["std"]),
        resize_mode="shortest", interpolation="bicubic")
    return model, transform


def descriptor(torch, model, transform, image):
    with torch.inference_mode():
        x = transform(image).unsqueeze(0).to(device="cpu", dtype=torch.float32)
        z = model.encode_image(x, normalize=True).detach().cpu().numpy()
    if (z.shape != (1, FEATURES) or not np.isfinite(z).all() or np.linalg.norm(z) <= 0):
        r.fail("Invalid frozen BioCLIP image descriptor")
    return z[0].astype(np.float32, copy=False)


def extract(fd, rows, boxes, features, method, encode):
    for i, row in enumerate(rows):
        raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
        if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
            r.fail("Development original bytes mismatch")
        im = v._image(raw)
        for name, image in (("whole", im), ("crop", s.crop_image(im, boxes[row["record_id"]]))):
            features[i][name][method] = encode(image)


def run(root, registry, registry_pin, boxes_file, boxes_pin, weights, config, usage,
        dino_weights=None, dino_config=None, *, hold_file, hold_pin):
    if usage != r.USAGE or (dino_weights is None) != (dino_config is None):
        r.fail("Explicit development usage and complete optional DINO pair required")
    if hold_file is None or hold_pin is None:
        r.fail("Current rights hold manifest and pin required")
    ancillary = [registry, boxes_file, hold_file, weights, config] + ([] if dino_weights is None else [dino_weights, dino_config])
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        obj, rows, boxes, eligible_count = s.reviewed_gallery(fd, registry, registry_pin, boxes_file, boxes_pin, ancillary, hold_file, hold_pin)
        features = [{"whole": {}, "crop": {}} for _ in rows]
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            # Pin bytes before importing optional dependencies or deserializing.
            data, cfg = pinned_inputs(fd, weights, config)
            if dino_weights is not None:
                config_data = v._private_read(fd, dino_config, h.MAX_CONFIG, "DINO config")
                v._pin(config_data, DINO_CONFIG_SHA256, "DINO config")
                weight_data = v._private_read(fd, dino_weights, h.BACKBONE_BYTES, "DINO weights")
                h._validate_backbone_config_bytes(config_data)
                h._validate_backbone_weight_bytes(weight_data)
            torch, open_clip = runtime()
            model, transform = load_bioclip(torch, open_clip, data, cfg)
            del data, cfg
            extract(fd, rows, boxes, features, "bioclip_frozen",
                    lambda image: descriptor(torch, model, transform, image))
            del model, transform
            # Serial encoder load, so the entire BioCLIP model is not retained
            # alongside DINO. No vectors or temporary images are written.
            if dino_weights is not None:
                model = h.load_backbone_bytes(weight_data, config_data)
                del weight_data, config_data
                extract(fd, rows, boxes, features, "dinov2_frozen",
                        lambda image: d._dino_descriptor(model, image))
                del model
    methods = ("bioclip_frozen",) if dino_weights is None else ("bioclip_frozen", "dinov2_frozen")
    return {"schema": "finder-source-photo-bioclip-aggregate-v1",
            "status": "previously_viewed_nominal_development_only",
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "pretraining_overlap": "unknown_not_certified",
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "rights_hold_manifest_sha256": hold_pin,
            "bioclip": {"name": BIOCLIP, "revision": REVISION, "weights_sha256": WEIGHTS_SHA256,
                        "config_sha256": CONFIG_SHA256, "weights_bytes": WEIGHTS_BYTES,
                        "torch_version": TORCH_VERSION, "openclip_version": OPENCLIP_VERSION,
                        "torchvision_version": VISION_VERSION, "feature_dimension": FEATURES},
            "dinov2": None if dino_weights is None else {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                        "weights_sha256": h.BACKBONE_SHA256, "config_sha256": DINO_CONFIG_SHA256},
            "eligible_registry_assets": eligible_count,
            "assets_without_box_review": eligible_count-len(rows),
            "contextual_assets": sum(x["modality"] in r.CONTEXT_MODALITIES for x in rows),
            "comparison_rule": s.COMPARISON_RULE,
            **s.aggregate(rows, features, methods, obj["rows"])}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256", "bioclip-weights", "bioclip-config"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    p.add_argument("--dino-weights")
    p.add_argument("--dino-config")
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.bioclip_weights, a.bioclip_config, a.usage, a.dino_weights, a.dino_config,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("BioCLIP development comparison blocked: invalid private inputs, pins, or exact local CPU runtime.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
