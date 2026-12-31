"""Offline, previously viewed Acanthurus development gallery comparison.

No fitting, threshold selection, model confidence, images, or individual
records are produced by this experiment. Use a rights-filtered, pinned
registry and baseline descriptor cache outside the repository.
"""
import argparse
from collections import Counter, defaultdict
import importlib.metadata
import json
from pathlib import Path
import socket
import sys
import time
from unittest.mock import patch

import numpy as np

from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_bioclip as b
from finder_audit import source_photo_gallery_cache as g
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as hold

BIOCAP = "imageomics/biocap"
REVISION = "4e544d1d08781b6afee77bd7c1a85d04bd567d1b"
CONFIG = "9b9e36594484422dd8921411178c1dc37c990a08fcea4a4eae969c4cf0b72341"
WEIGHTS = "c3f1f605e7e7fa7dea72ea4bf1b487af8297edd59e2b802cb28e939ca0103d48"
WEIGHTS_BYTES = 598_516_980
METHODS = (*g.MODELS, "biocap_frozen")
VIEWS = ("whole", "crop")
CACHE_RUNTIME = {"numpy": "2.3.5", "open_clip_torch": "2.32.0",
                 "pillow": "13.0.0", "python": "3.12.16",
                 "safetensors": "0.5.3", "torch": "2.6.0+cpu",
                 "torchvision": "0.21.0+cpu", "transformers": "4.48.3"}


def load_biocap(fd):
    config = v._private_read(fd, "open_clip_config.json", h.MAX_CONFIG, "BioCAP config")
    raw = v._private_read(fd, "open_clip_model.safetensors", WEIGHTS_BYTES, "BioCAP weights")
    v._pin(config, CONFIG, "BioCAP config")
    v._pin(raw, WEIGHTS, "BioCAP weights")
    if len(raw) != WEIGHTS_BYTES:
        r.fail("BioCAP weights size mismatch")
    cfg = h._json(config, "BioCAP config")
    torch, open_clip = b.runtime()
    import safetensors.torch
    if importlib.metadata.version("safetensors") != CACHE_RUNTIME["safetensors"]:
        r.fail("Unexpected safetensors runtime")
    state = safetensors.torch.load(raw)
    if not state or any(type(k) is not str or type(x) is not torch.Tensor
                        or x.device.type != "cpu" for k, x in state.items()):
        r.fail("BioCAP must be a CPU tensor dictionary")
    model = open_clip.CLIP(**cfg["model_cfg"]).cpu().float()
    model.load_state_dict(state, strict=True)
    del state, raw
    model.eval().requires_grad_(False)
    transform = open_clip.image_transform(
        cfg["model_cfg"]["vision_cfg"]["image_size"], is_train=False,
        mean=tuple(cfg["preprocess_cfg"]["mean"]),
        std=tuple(cfg["preprocess_cfg"]["std"]),
        resize_mode="shortest", interpolation="bicubic")
    return torch, model, transform


def compare(rows, features):
    # Identical leave-credit/event-out 1NN rule as the existing comparison;
    # add normalized class-centroid comparator, with no parameter fitting.
    out = {"nearest": s.aggregate(rows, features, METHODS),
           "centroid": {}}
    for view in VIEWS:
        out["centroid"][view] = {}
        for method in METHODS:
            total = Counter()
            successes = Counter()
            for i, q in enumerate(rows):
                label = q["taxon"]["name"]
                if label not in s.TARGETS:
                    continue
                grouped = defaultdict(list)
                for j, item in enumerate(rows):
                    if s.allowed(q, item):
                        grouped[item["taxon"]["name"]].append(features[j][view][method])
                if label not in grouped or len(grouped) < 2:
                    continue
                scores = {}
                for name, vectors in grouped.items():
                    centroid = np.mean(vectors, axis=0, dtype=np.float64)
                    norm = np.linalg.norm(centroid)
                    if not np.isfinite(norm) or norm <= 0:
                        r.fail("Invalid centroid")
                    scores[name] = float(np.dot(features[i][view][method], centroid / norm))
                prediction = min(scores, key=lambda label: (-scores[label], label))
                total[label] += 1
                successes[label] += prediction == label
            out["centroid"][view][method] = {
                "nominal_hits": sum(successes.values()),
                "supported": sum(total.values()),
                "by_source_label": {name: {"hits": successes[name], "supported": total[name]}
                                    for name in sorted(total)}}
    return out


def run(a):
    if a.usage != r.USAGE:
        r.fail("Only explicit development usage accepted")
    ancillary = [a.registry, a.boxes, a.holds, a.cache]
    if len(set(ancillary)) != 4:
        r.fail("Distinct inputs required")
    with v._root_fd(a.private_root) as fd, v._root_fd(a.model_root) as mfd:
        obj, rows, boxes, _ = s.reviewed_gallery(
            fd, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256, ancillary)
        hold_raw = v._private_read(fd, a.holds, hold.MAX_JSON, "rights hold")
        v._pin(hold_raw, a.holds_sha256, "rights hold")
        held = hold.read_holds(hold_raw, a.registry_sha256, obj["rows"])
        if set(held) & set(boxes):
            r.fail("Explicit hold still in gallery")
        hold.require_all_linked_gallery_held(obj["rows"], held, set(boxes))
        g.verify_crops(fd, rows, boxes)
        cache = g.parse_cache(v._private_read(fd, a.cache, g.MAX_CACHE, "baseline cache"),
                              a.cache_sha256, a.registry_sha256, a.boxes_sha256,
                              CACHE_RUNTIME, rows, boxes)
        features = [{view: {method: cache[row["record_id"]][method][view]
                            for method in g.MODELS} for view in VIEWS} for row in rows]
        start = time.monotonic()
        with patch.object(socket.socket, "connect", d._network_blocked), \
             patch.object(socket.socket, "connect_ex", d._network_blocked), \
             patch.object(socket, "create_connection", d._network_blocked):
            torch, model, transform = load_biocap(mfd)
            b.extract(fd, rows, boxes, features, "biocap_frozen",
                      lambda image: b.descriptor(torch, model, transform, image))
        elapsed = time.monotonic() - start
        result = compare(rows, features)
    return {"schema": "finder-acanthurus-biocap-dev-v1",
            "usage": r.USAGE, "pretraining_overlap": "unknown_not_certified",
            "previously_viewed": True, "identification": None, "confidence": None,
            "status": "abstain", "training_performed": False, "model_eligible": False,
            "scientific_validation": False, "independence_certified": False,
            "registry_sha256": a.registry_sha256, "boxes_sha256": a.boxes_sha256,
            "holds_sha256": a.holds_sha256, "cache_sha256": a.cache_sha256,
            "gallery_count": len(rows), "held_registry_count": len(held),
            "biocap": {"model": BIOCAP, "revision": REVISION,
                       "weights_sha256": WEIGHTS, "config_sha256": CONFIG,
                       "weights_bytes": WEIGHTS_BYTES,
                       "device": "cpu", "runtime": {**{k: CACHE_RUNTIME[k] for k in
                         ("torch", "torchvision", "open_clip_torch", "safetensors")}},
                       "elapsed_seconds_model_and_views": round(elapsed, 3), "views_processed": 2*len(rows)},
            **result}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("private-root", "model-root"):
        p.add_argument("--" + name, required=True, type=Path)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256",
                 "holds", "holds-sha256", "cache", "cache-sha256"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--usage", required=True, choices=[r.USAGE])
    a = p.parse_args(argv)
    try:
        result = run(a)
    except (h.NasoFieldError, ValueError, OSError, TypeError, RuntimeError,
            KeyError, ImportError, Warning):
        print("BioCAP comparison blocked: invalid development inputs, pins, or runtime.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
