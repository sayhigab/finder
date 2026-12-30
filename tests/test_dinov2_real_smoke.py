"""Opt-in, offline engineering smoke; never uses a dataset, label or head."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

CONFIG_ENV = "FINDER_DINOV2_SMOKE_CONFIG"
WEIGHTS_ENV = "FINDER_DINOV2_SMOKE_WEIGHTS"
CONFIG_BYTES = 547
CONFIG_SHA256 = "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d"
SUCCESS = "DINOv2 local synthetic CPU smoke OK"


class DINOv2RealSmoke(unittest.TestCase):
    @unittest.skipUnless(os.environ.get(CONFIG_ENV) and os.environ.get(WEIGHTS_ENV),
                         "Set both explicit local DINOv2 smoke paths to opt in")
    def test_pinned_encoder_offline(self):
        # Isolate the process so the permanent network audit hook and CPU-thread
        # settings never affect other tests. Capture output to avoid exposing paths.
        env = dict(os.environ, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_DATASETS_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1",
                   CUDA_VISIBLE_DEVICES="", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                   PYTHONDONTWRITEBYTECODE="1")
        try:
            run = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                  "--run-offline-smoke"], env=env,
                                 capture_output=True, text=True, timeout=180)
        except (OSError, subprocess.TimeoutExpired):
            self.fail("DINOv2 smoke process could not finish (paths withheld)")
        # Never echo raw stdout/stderr or exceptions: dependencies may log paths.
        if run.returncode:
            safe = next((line for line in run.stdout.splitlines()
                         if line in {"FAIL network", "FAIL integrity", "FAIL dependency",
                                     "FAIL encode", "FAIL repeatability"}), "FAIL process")
            self.fail(safe)
        self.assertTrue(SUCCESS in run.stdout.splitlines(),
                        "DINOv2 smoke did not return its success marker")


def _worker():
    stage = "network"
    blocked = 0

    def deny_socket(event, args):
        nonlocal blocked
        # Merely constructing a socket is not a connection; Python/torch
        # imports probe socket capabilities. Block address resolution,
        # connection, listening and datagram transmission instead.
        if event == "socket.bind" and args[1] in {("::1", 0), ("127.0.0.1", 0)}:
            # urllib3 probes IPv6 capability with an ephemeral local bind.
            # No outbound connection or datagram is permitted.
            return
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo",
                     "socket.gethostbyname", "socket.gethostbyaddr",
                     "socket.getnameinfo", "socket.sendto", "socket.sendmsg"}:
            blocked += 1
            raise PermissionError("Network disabled during DINOv2 smoke")

    # CPython audit hook installed before optional library imports, not only
    # patched Hub calls. Verify this guard locally without attempting a connection.
    sys.addaudithook(deny_socket)
    try:
        try:
            sys.audit("socket.connect", None, ("127.0.0.1", 0))
        except PermissionError:
            pass
        if blocked != 1:
            raise RuntimeError
        blocked = 0

        stage = "integrity"
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
        from finder_audit import naso_field_head as encoder
        config = encoder._read(os.environ[CONFIG_ENV], encoder.MAX_CONFIG,
                               "backbone config")
        if len(config) != CONFIG_BYTES or encoder._digest(config) != CONFIG_SHA256:
            raise ValueError
        encoder._validate_backbone_config_bytes(config)
        weights = encoder.verify_backbone_bytes(os.environ[WEIGHTS_ENV])

        stage = "dependency"
        import io
        import numpy as np
        from PIL import Image, ImageDraw
        import torch
        torch.set_num_threads(1)
        torch.set_num_interop_threads(1)
        if torch.get_num_threads() != 1 or torch.get_num_interop_threads() != 1:
            raise RuntimeError

        # Deterministic geometric image in memory; no filesystem image or class.
        stage = "encode"
        model = encoder.load_backbone_bytes(weights, config)
        if model.training or any(p.device.type != "cpu" or p.requires_grad
                                for p in model.parameters()):
            raise ValueError
        source = Image.new("RGB", (173, 109), (20, 60, 130))
        draw = ImageDraw.Draw(source)
        draw.rectangle((7, 12, 98, 58), fill=(241, 191, 12))
        draw.ellipse((72, 32, 162, 102), fill=(35, 210, 100))
        draw.line((0, 108, 172, 0), fill=(220, 35, 60), width=5)
        buffer = io.BytesIO()
        source.save(buffer, format="PNG")
        pixels = buffer.getvalue()
        first = encoder.encode_image_bytes(model, pixels)
        second = encoder.encode_image_bytes(model, pixels)

        stage = "repeatability"
        for vector in (first, second):
            if (vector.shape != (384,) or vector.dtype != np.float32
                    or not np.isfinite(vector).all()):
                raise ValueError
        if not np.array_equal(first, second) or first.tobytes() != second.tobytes():
            raise ValueError
        if blocked:
            stage = "network"
            raise RuntimeError
        print(SUCCESS)
        print(json.dumps({"config_bytes": len(config),
                          "config_sha256": encoder._digest(config),
                          "weights_bytes": len(weights),
                          "weights_sha256": encoder._digest(weights),
                          "feature_dimension": 384, "finite": True,
                          "byte_equal_same_process": True, "cpu_threads": 1,
                          "network_attempts": blocked}, sort_keys=True))
        return 0
    except Exception:
        print(f"FAIL {'network' if blocked else stage}")
        return 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--run-offline-smoke"]:
        raise SystemExit(_worker())
    unittest.main()
