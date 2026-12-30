import copy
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
