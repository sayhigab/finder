"""Offline reproducible FP32 DINOv2 export without a photograph or private bank.

This developer utility admits only the already parity-checked exact graph.
It does not download, train, install packages or identify taxa.
"""
import argparse
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
from unittest.mock import patch

import numpy as np

from . import naso_field_head as h
from . import source_photo_dino_onnx as o
from . import source_photo_query as q
from . import fish_dev_retrieval as d

VERSIONS = {
    "torch": "2.6.0+cpu",
    "torchvision": "0.21.0+cpu",
    "transformers": "4.48.3",
    "safetensors": "0.5.3",
    "onnx": "1.17.0",
    "onnxruntime": o.RUNTIME_VERSION,
}
OPSET = 17


def read_inputs(weights, config):
    """Pin immutable local input bytes before importing optional runtimes."""
    raw_config = h._read(config, h.MAX_CONFIG, "export config")
    if h._digest(raw_config) != q.CONFIG_SHA256:
        raise h.NasoFieldError("Exact export config digest required")
    h._validate_backbone_config_bytes(raw_config)
    raw_weights = h.verify_backbone_bytes(weights)
    return raw_weights, raw_config


def synthetic_inputs():
    zero = np.zeros(o.INPUT_SHAPE, dtype=np.float32)
    pattern = (np.arange(zero.size, dtype=np.int32) % 256).astype(np.float32)
    pattern = pattern.reshape(o.INPUT_SHAPE) / np.float32(127.5) - np.float32(1)
    return zero, pattern


def parity(reference, observed):
    for x in (reference, observed):
        if not isinstance(x, np.ndarray) or x.dtype != np.float32 or x.shape != o.TOKEN_SHAPE or not np.isfinite(x).all():
            raise h.NasoFieldError("Invalid export smoke token contract")
    a, b = reference[0, 0].astype(np.float64), observed[0, 0].astype(np.float64)
    norm_a, norm_b = np.linalg.norm(a), np.linalg.norm(b)
    if min(norm_a, norm_b) <= 0 or not np.isfinite([norm_a, norm_b]).all():
        raise h.NasoFieldError("Invalid synthetic CLS norm")
    error = float(np.max(np.abs(reference - observed)))
    cosine = float(np.dot(a / norm_a, b / norm_b))
    if not np.isfinite([error, cosine]).all() or error > .001 or cosine < .99999:
        raise h.NasoFieldError("Synthetic export parity check failed")
    return {"max_abs_all_tokens": error, "cls_cosine": cosine}


def check_graph_bytes(raw):
    if type(raw) is not bytes or len(raw) != o.GRAPH_BYTES or h._digest(raw) != o.GRAPH_SHA256:
        raise h.NasoFieldError("Export did not reproduce the previously checked FP32 graph")


def output_destination(path):
    p = Path(path)
    if not p.parent.is_dir() or p.exists() or p.is_symlink():
        raise h.NasoFieldError("New output file in an existing directory required")
    return p


def publish_verified(raw, scratch, output):
    """Publish exact checked bytes without overwriting an existing file.

    A hard link in the same filesystem is atomic and exclusive. Unsupported
    filesystems fail instead of using a potentially overwriting fallback.
    """
    check_graph_bytes(raw)
    verified = Path(scratch) / "verified.fp32"
    with verified.open("xb") as file:
        file.write(raw)
        file.flush()
        os.fsync(file.fileno())
    os.link(verified, output)


def run(weights, config, output, usage):
    if usage != o.USAGE:
        raise h.NasoFieldError("Explicit development-only usage required")
    output = output_destination(output)
    raw_weights, raw_config = read_inputs(weights, config)
    def no_network(*args, **kwargs):
        raise h.NasoFieldError("Network disabled for offline export")
    with patch.object(socket.socket, "connect", no_network), \
         patch.object(socket.socket, "connect_ex", no_network), \
         patch.object(socket, "create_connection", no_network):
        import torch
        import torchvision
        import transformers
        import safetensors
        import onnx
        import onnxruntime
        modules = (torch, torchvision, transformers, safetensors, onnx, onnxruntime)
        versions = dict(zip(VERSIONS, (m.__version__ for m in modules)))
        if versions != VERSIONS:
            raise h.NasoFieldError("Exact previously checked export runtime required")
        d.configure_cpu_threads(torch)
        model = h.load_backbone_bytes(raw_weights, raw_config)

        class Wrapper(torch.nn.Module):
            def __init__(self, mod):
                super().__init__()
                self.mod = mod

            def forward(self, pixel_values):
                return self.mod(pixel_values=pixel_values).last_hidden_state.reshape(o.TOKEN_SHAPE)

        wrap = Wrapper(model).eval()
        samples = synthetic_inputs()
        # Same-filesystem private scratch; temporary export is never a product.
        with tempfile.TemporaryDirectory(prefix=".finder-fp32-", dir=output.parent) as tmp:
            graph_path = Path(tmp) / "export.onnx"
            with torch.inference_mode():
                torch.onnx.export(wrap, torch.from_numpy(samples[0]), str(graph_path),
                                  opset_version=OPSET, input_names=["pixel_values"],
                                  output_names=["tokens"], dynamo=False,
                                  external_data=False, do_constant_folding=True)
            raw_graph = h._read(graph_path, o.GRAPH_BYTES, "local export graph")
            check_graph_bytes(raw_graph)
            # Exact SHA binds the graph structure and all embedded weights to
            # the previously checked graph; the runtime also checks its I/O.
            encoder = o.DinoOnnxEncoder(raw_graph)
            diagnostics = [parity(h._encode_tokens(model, x), encoder.encode_pixels(x))
                           for x in samples]
            publish_verified(raw_graph, tmp, output)
    return {
        "schema": "finder-dino-onnx-public-export-v1",
        "usage": o.USAGE,
        "status": "exact_graph_reproduced",
        "model_revision": h.BACKBONE_REVISION,
        "weights_sha256": h.BACKBONE_SHA256,
        "config_sha256": q.CONFIG_SHA256,
        "graph_sha256": o.GRAPH_SHA256,
        "graph_bytes": o.GRAPH_BYTES,
        "runtime": versions,
        "opset": OPSET,
        "input_shape": list(o.INPUT_SHAPE),
        "token_shape": list(o.TOKEN_SHAPE),
        "synthetic_parity": dict(zip(("zero", "modular_pattern"),diagnostics)),
        "private_bank_required": False,
        "photo_data_used": False,
        "identified_taxon": None,
        "confidence": None,
        "model_eligible": False,
        "scientific_validation": False,
        "training_performed": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--usage", choices=[o.USAGE], required=True)
    args = parser.parse_args(argv)
    try:
        result = run(args.weights, args.config, args.output, args.usage)
    except Exception:
        print("Development export blocked: invalid pinned input, runtime, graph parity or destination.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
