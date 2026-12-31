import copy
import contextlib
import io
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h

ROOT = Path(__file__).resolve().parents[1]


class CPUThreadPolicyTests(unittest.TestCase):
    class Runtime:
        def __init__(self, intra=4, inter=4, initialized=False, ignore=False):
            self.intra, self.inter = intra, inter
            self.initialized, self.ignore = initialized, ignore
            self.calls = []

        def get_num_threads(self): return self.intra
        def get_num_interop_threads(self): return self.inter
        def set_num_threads(self, n):
            self.calls.append(("intra", n))
            if not self.ignore: self.intra = n
        def set_num_interop_threads(self, n):
            if self.initialized:
                raise RuntimeError("parallel work already started")
            self.calls.append(("inter", n))
            if not self.ignore: self.inter = n
            self.initialized = True

    def test_repeat_runtime_does_not_reset_interop(self):
        torch = self.Runtime()
        d.configure_cpu_threads(torch)
        d.configure_cpu_threads(torch)
        self.assertEqual(torch.calls, [("intra", 1), ("inter", 1)])
        self.assertEqual((torch.get_num_threads(), torch.get_num_interop_threads()), (1, 1))

    def test_already_compliant_runtime_can_be_reused(self):
        torch = self.Runtime(intra=1, inter=1, initialized=True)
        d.configure_cpu_threads(torch)
        self.assertEqual(torch.calls, [])

    def test_incompatible_started_runtime_fails(self):
        with self.assertRaises(h.NasoFieldError):
            d.configure_cpu_threads(self.Runtime(intra=1, inter=3, initialized=True))

    def test_ignored_setting_fails(self):
        with self.assertRaises(h.NasoFieldError):
            d.configure_cpu_threads(self.Runtime(ignore=True))


class DevRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        rows = []
        for i, label in enumerate(("SECRET_ALPHA", "SECRET_ALPHA", "SECRET_BETA", "SECRET_BETA", "SECRET_SINGLE")):
            # Distinct opaque, synthetic originals; crop removes metadata bands.
            a = np.zeros((64, 100, 3), dtype=np.uint8)
            a[16:48, :, 0 if i < 2 else 1 if i < 4 else 2] = 200 + i
            p = self.root / f"private-{i}.png"
            Image.fromarray(a).save(p)
            p.chmod(0o600)
            raw = p.read_bytes()
            rows.append({"file": p.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                         "label": label, "voucher": f"SECRET_VOUCHER_{i}", "rectangles": [["private band", 0, 0, 99, 9]]})
        self.obj = {"schema": d.SCHEMA, "usage": "development_only", "exposure": "previously_viewed",
                    "source_scope": "same_source", "crop_rule": d.CROP_RULE,
                    "crop_reviewed_before_scores": True, "rows": rows}

    def manifest(self, obj=None):
        p = self.root / "manifest.json"
        p.write_text(json.dumps(self.obj if obj is None else obj))
        p.chmod(0o600)
        return hashlib.sha256(p.read_bytes()).hexdigest()

    def call(self, pin=None):
        return d.run(self.root, "manifest.json", pin or self.manifest())

    def cli(self, pin, *extra):
        return subprocess.run([sys.executable, "-m", "finder_audit.fish_dev_retrieval",
                               "--private-root", str(self.root), "--manifest", "manifest.json",
                               "--manifest-sha256", pin, *extra],
                              capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(ROOT / "src")})

    def test_actual_entry_point_aggregate_only(self):
        result = self.cli(self.manifest())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("SECRET", result.stdout)
        self.assertNotIn("private-", result.stdout)
        out = json.loads(result.stdout)
        self.assertEqual((out["vouchers"], out["nominal_labels"], out["query_labels"],
                          out["queries"], out["gallery_size_per_query"]), (5, 3, 2, 4, 4))
        self.assertEqual(set(out["method"]), set(d.METHODS))
        self.assertFalse(out["scientific_validation"])
        self.assertFalse(out["model_eligible"])
        self.assertIsNone(out["confidence"])
        self.assertAlmostEqual(out["uniform_gallery_expected"], .25)
        self.assertEqual(out, self.call())

    def test_reject_heldout_and_unreviewed_before_pixels(self):
        for key, x in (("usage", "test"), ("exposure", "unseen"), ("source_scope", "multi_source"),
                       ("crop_reviewed_before_scores", False), ("crop_rule", "auto")):
            obj = copy.deepcopy(self.obj)
            obj[key] = x
            pin = self.manifest(obj)
            with patch.object(d, "crop_image") as image:
                with self.assertRaises(h.NasoFieldError):
                    self.call(pin)
                image.assert_not_called()

    def test_pin_rejects_before_image(self):
        self.manifest()
        with patch.object(d, "crop_image") as image:
            with self.assertRaises(h.NasoFieldError):
                self.call("0" * 64)
            image.assert_not_called()

    def test_reject_duplicates_paths_and_bad_crop(self):
        for key in ("voucher", "file", "sha256"):
            obj = copy.deepcopy(self.obj)
            obj["rows"][1][key] = obj["rows"][0][key]
            with self.assertRaises(h.NasoFieldError):
                self.call(self.manifest(obj))
        for box in (["meta", 0, 10, 20, 11], ["meta", 0, 0, 100, 8]):
            obj = copy.deepcopy(self.obj)
            obj["rows"][0]["rectangles"] = [box]
            with self.assertRaises(h.NasoFieldError):
                self.call(self.manifest(obj))
        obj = copy.deepcopy(self.obj)
        obj["rows"][0]["file"] = "../private.png"
        with self.assertRaises(h.NasoFieldError):
            self.call(self.manifest(obj))

    def test_original_integrity_and_safe_errors(self):
        pin = self.manifest()
        p = self.root / self.obj["rows"][0]["file"]
        p.write_bytes(b"changed")
        r = self.cli(pin)
        self.assertEqual(r.returncode, 2)
        self.assertEqual(r.stdout, "")
        self.assertNotIn("SECRET", r.stderr)
        self.assertNotIn(str(self.root), r.stderr)

    def test_optional_encoder_without_weights_fails_closed(self):
        pin = self.manifest()
        for args in (("--backbone", "absent.safetensors"),
                     ("--backbone", "absent.safetensors", "--backbone-config", "absent.json")):
            result = self.cli(pin, *args)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
        with patch.object(d, "_load_dino") as load:
            with self.assertRaises(h.NasoFieldError):
                d.run(self.root, "manifest.json", pin, "manifest.json", "config.json")
            load.assert_not_called()

    def test_optional_encoder_mock_aggregate_and_network_guard(self):
        pin = self.manifest()
        model = object()
        z = np.ones(h.FEATURES, dtype=np.float32)
        def fake_encode(m, data):
            self.assertIs(m, model)
            self.assertTrue(data.startswith(b"\x89PNG"))
            import socket
            with self.assertRaises(RuntimeError):
                socket.create_connection(("example.invalid", 80))
            return z
        with patch.object(d, "_load_dino", return_value=model), patch.object(h, "encode_image_bytes", side_effect=fake_encode):
            out = d.run(self.root, "manifest.json", pin, "weights.safetensors", "config.json")
        self.assertEqual(out["encoder"]["feature_dimension"], h.FEATURES)
        self.assertIn("dinov2_frozen", out["method"])
        self.assertEqual(out["method"]["dinov2_frozen"]["n"], 4)
        self.assertFalse(out["scientific_validation"])
        self.assertNotIn("SECRET", json.dumps(out))

    def test_region_pooling_excludes_letterbox_and_rejects_invalid_tokens(self):
        tokens = np.zeros((1, 257, h.FEATURES), dtype=np.float32)
        tokens[0, 0, 3] = 1
        # 224x112 content exactly occupies y-centres rows 4 through 11.
        patches = tokens[0, 1:].reshape(16, 16, h.FEATURES)
        patches[:, :, 3] = 100
        for x in range(16):
            region = min(2, int((x + .5) / 16 * 3))
            patches[4:12, x, :] = 0
            patches[4:12, x, region] = 2
        cls, region = d._region_descriptors(tokens, (200, 100))
        np.testing.assert_array_equal(cls, np.eye(h.FEATURES, dtype=np.float32)[3])
        np.testing.assert_array_equal(region, np.eye(h.FEATURES, dtype=np.float32)[:3])
        # Portrait content occupies only columns 4 through 11.
        patches[:, :, :] = 0
        patches[:, :, 3] = 100
        for x in range(4, 12):
            region_id = min(2, int((x + .5 - 4) / 8 * 3))
            patches[:, x, :] = 0
            patches[:, x, region_id] = 2
        _, region = d._region_descriptors(tokens, (100, 200))
        np.testing.assert_array_equal(region, np.eye(h.FEATURES, dtype=np.float32)[:3])
        for bad in (tokens[:, :-1], tokens.astype(np.float64),
                    np.full_like(tokens, np.nan), np.zeros_like(tokens)):
            with self.assertRaises(h.NasoFieldError):
                d._region_descriptors(bad, (200, 100))
        with self.assertRaises(h.NasoFieldError):
            d._region_descriptors(tokens, (1, 224))

    def test_region_similarities_fixed_and_reversed(self):
        a = {"dinov2_frozen": np.array([1., 0.]), "_regions": np.eye(3)}
        b = {"dinov2_frozen": np.array([0., 1.]), "_regions": np.eye(3)[::-1]}
        self.assertAlmostEqual(d._similarity(a, b, "three_regions_direct"), 1 / 3)
        self.assertEqual(d._similarity(a, b, "three_regions_reverse_max"), 1)
        self.assertEqual(d._similarity(a, b, "cls_and_regions_equal_weight"), .5)
        self.assertEqual(d._similarity(a, a, "dinov2_frozen"), 1)

    def test_region_tie_uses_original_sha_and_excludes_singletons_as_queries(self):
        rows = [{"voucher": str(i), "label": label, "sha256": sha}
                for i, (label, sha) in enumerate((("a", "2"), ("a", "3"), ("b", "1")))]
        features = [{"dinov2_frozen": np.ones(1), "_regions": np.ones((3, 1))}
                    for _ in rows]
        out = d.aggregate(rows, features, d.REGION_METHODS)
        self.assertEqual(out["queries"], 2)
        self.assertEqual(out["gallery_size_per_query"], 2)
        for method in d.REGION_METHODS:
            self.assertEqual(out["method"][method]["hits"], 0)

    def test_regions_cli_reject_without_encoder_and_preserve_baselines(self):
        pin = self.manifest()
        for extra in ((), ("--backbone", "weights.safetensors"),
                      ("--backbone", "weights.safetensors", "--backbone-config", "config.json")):
            out = self.cli(pin, "--experimental-regions", *extra)
            self.assertEqual(out.returncode, 2)
            self.assertEqual(out.stdout, "")
        z = np.ones(h.FEATURES, dtype=np.float32)
        tokens = np.ones((1, 257, h.FEATURES), dtype=np.float32)
        def fake_tokens(model, pixels):
            import socket
            self.assertEqual(pixels.shape, (1, 3, h.INPUT_SIZE, h.INPUT_SIZE))
            with self.assertRaises(RuntimeError):
                socket.create_connection(("example.invalid", 80))
            return tokens
        with patch.object(d, "_load_dino", return_value=object()), patch.object(h, "encode_image_bytes", return_value=z), patch.object(h, "_encode_tokens", side_effect=fake_tokens):
            args = (self.root, "manifest.json", pin, "weights.safetensors", "config.json")
            baseline = d.run(*args)
            experimental = d.run(*args, experimental_regions=True)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                ret = d.main(["--private-root", str(self.root), "--manifest", "manifest.json",
                              "--manifest-sha256", pin, "--backbone", "weights.safetensors",
                              "--backbone-config", "config.json", "--experimental-regions"])
            self.assertEqual(ret, 0)
            self.assertEqual(json.loads(out.getvalue()), experimental)
        self.assertEqual(set(experimental["method"]), set(baseline["method"]) | set(d.REGION_METHODS))
        for method in baseline["method"]:
            self.assertEqual(baseline["method"][method], experimental["method"][method])
        self.assertFalse(experimental["model_eligible"])
        self.assertFalse(experimental["scientific_validation"])
        self.assertIsNone(experimental["confidence"])
        self.assertNotIn("SECRET", json.dumps(experimental))
        heldout = copy.deepcopy(self.obj)
        heldout["usage"] = "test"
        with patch.object(d, "_load_dino") as load, patch.object(d, "crop_image") as crop:
            with self.assertRaises(h.NasoFieldError):
                d.run(self.root, "manifest.json", self.manifest(heldout),
                      "weights.safetensors", "config.json", experimental_regions=True)
            load.assert_not_called()
            crop.assert_not_called()

    def test_link_permission_and_git_rejections(self):
        pin = self.manifest()
        p = self.root / self.obj["rows"][0]["file"]
        p.chmod(0o644)
        with self.assertRaises(h.NasoFieldError):
            self.call(pin)
        p.chmod(0o600)
        alias = self.root / "alias.png"
        alias.hardlink_to(p)
        with self.assertRaises(h.NasoFieldError):
            self.call(pin)
        alias.unlink()
        p.rename(alias)
        p.symlink_to(alias)
        with self.assertRaises(h.NasoFieldError):
            self.call(pin)
        p.unlink()
        alias.rename(p)
        (self.root / ".git").mkdir()
        with self.assertRaises(h.NasoFieldError):
            self.call(pin)


if __name__ == "__main__":
    unittest.main()
