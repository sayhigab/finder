"""Synthetic interface tests only: no real Naso images, weights or accuracy."""
import builtins
import copy
import hashlib
import io
import warnings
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

from finder_audit import naso_field_head as f
from finder_audit.naso_field_manifest import CANDIDATES, PROTOCOL
from finder_audit.naso_manifest import NASO, SNAPSHOT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class NasoFieldHeadTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.plan = self.root / "PRIVATE_PLAN.json"
        self.rationale = self.root / "PRIVATE_RATIONALE.json"
        self.head_path = self.root / "PRIVATE_HEAD.json"
        self.config_path = self.root / "config.json"
        self.weights = self.root / "model.safetensors"
        self.image_path = self.root / "PRIVATE_IMAGE.png"
        self.targets = tuple(sorted(CANDIDATES))[:3]
        self.write_registration(self.targets)
        self.write_head(self.payload())
        self.config_path.write_text(json.dumps(f.EXPECTED_CONFIG), encoding="utf-8")
        self.image_path = self.root / "PRIVATE_IMAGE.png"
        Image.new("RGB", (32, 16), (10, 20, 30)).save(self.image_path)

    def tearDown(self):
        self.temp.cleanup()

    def write_registration(self, targets):
        self.rationale.write_text(json.dumps({
            "selection_basis": {"categories": ["metadata"], "detail": "SYNTHETIC_BASIS"},
            "omissions": {str(i): {"categories": ["rights"], "reason": "SYNTHETIC_REASON"}
                          for i in CANDIDATES - set(targets)},
        }), encoding="utf-8")
        self.plan.write_text(json.dumps({
            "schema_version": 1, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
            "planned_date": "2026-12-30", "target_aphia_ids": list(targets),
            "rationale_sha256": digest(self.rationale),
        }), encoding="utf-8")

    def payload(self):
        n = len(self.targets)
        return {
            "schema": f.SCHEMA, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
            "plan_sha256": digest(self.plan), "rationale_sha256": digest(self.rationale),
            "backbone": f.BACKBONE, "backbone_revision": f.BACKBONE_REVISION,
            "backbone_sha256": f.BACKBONE_SHA256, "feature_dimension": f.FEATURES,
            "preprocess": f.PREPROCESS, "labels": [{"aphia_id": i, "accepted_name": NASO[i]}
                                                   for i in self.targets],
            "status": f.STATUS, "threshold": None, "mean": [0] * f.FEATURES,
            "scale": [1] * f.FEATURES, "coef": [[0] * f.FEATURES for _ in range(n)],
            "intercept": list(range(n)),
        }

    def write_head(self, payload):
        self.head_path.write_text(json.dumps(payload), encoding="utf-8")

    def load(self):
        return f.load_head(self.head_path, digest(self.head_path), self.plan, self.rationale)

    def test_numeric_ranking_always_abstains(self):
        head = self.load()
        result = head.classify(np.zeros(f.FEATURES))
        self.assertEqual(result["status"], "abstain")
        self.assertIsNone(result["scientific_name"])
        self.assertIsNone(result["aphia_id"])
        self.assertIsNone(result["threshold"])
        self.assertIsNone(result["identification_rank"])
        self.assertFalse(result["scientific_validation"])
        self.assertFalse(result["scientific_accuracy_measured"])
        self.assertFalse(result["image_modality_verified"])
        self.assertFalse(result["controlled_transfer_validated"])
        self.assertFalse(result["training_authorized_by_interface"])
        self.assertEqual([r["aphia_id"] for r in result["candidates"]], list(reversed(self.targets)))
        self.assertEqual([r["raw_logit"] for r in result["candidates"]], [2.0, 1.0, 0.0])
        self.assertNotIn("probabilities", result)
        self.assertTrue(all(set(r) == {"aphia_id", "accepted_name", "raw_logit"}
                            for r in result["candidates"]))

    def test_four_classes_and_ties_are_deterministic(self):
        self.targets = tuple(sorted(CANDIDATES))
        self.write_registration(self.targets)
        p = self.payload()
        p["intercept"] = [3] * 4
        self.write_head(p)
        h = self.load()
        r = h.classify(np.ones(f.FEATURES), 4)
        self.assertEqual([c["aphia_id"] for c in r["candidates"]], list(self.targets))
        self.assertEqual(r["status"], "abstain")

    def test_validation_claim_or_threshold_rejected(self):
        for status, threshold in [(f.STATUS, 0.99), ("validated", None),
                                  ("validated", 0.5), (f.STATUS, "null"),
                                  (f.STATUS, False)]:
            with self.subTest(status=status, threshold=threshold):
                p = self.payload()
                p["status"], p["threshold"] = status, threshold
                self.write_head(p)
                with self.assertRaisesRegex(ValueError, "unvalidated.*null"):
                    self.load()

    def test_binding_to_preregistration_names_order_config(self):
        invalid = []
        p = self.payload(); p["labels"].reverse(); invalid.append(p)
        p = self.payload(); p["labels"][0]["accepted_name"] = "Naso invented"; invalid.append(p)
        p = self.payload(); p["labels"][0]["aphia_id"] = 278005; invalid.append(p)
        p = self.payload(); p["labels"][0]["aphia_id"] = float(self.targets[0]); invalid.append(p)
        p = self.payload(); p["labels"].append(copy.deepcopy(p["labels"][0])); invalid.append(p)
        p = self.payload(); p["feature_dimension"] = 384.0; invalid.append(p)
        p = self.payload(); p["taxonomy_snapshot"] = "2027-01-01"; invalid.append(p)
        p = self.payload(); p["preprocess"] = "center-crop"; invalid.append(p)
        p = self.payload(); p["backbone_revision"] = "main"; invalid.append(p)
        p = self.payload(); p["backbone_sha256"] = "0"*64; invalid.append(p)
        p = self.payload(); p["plan_sha256"] = "0"*64; invalid.append(p)
        p = self.payload(); p["scientific_validation"] = True; invalid.append(p)
        for p in invalid:
            self.write_head(p)
            with self.assertRaises(ValueError):
                self.load()

    def test_plan_and_rationale_bytes_are_bound_and_not_leaked(self):
        head = self.payload()
        self.rationale.write_text('{"PRIVATE":true}', encoding="utf-8")
        self.write_head(head)
        with self.assertRaisesRegex(ValueError, "private field preregistration") as caught:
            self.load()
        self.assertNotIn("PRIVATE", str(caught.exception))
        self.write_registration(self.targets)
        self.plan.write_text(self.plan.read_text() + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not match"):
            self.load()

    def test_head_digest_and_bounded_duplicate_json(self):
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            f.load_head(self.head_path, "0"*64, self.plan, self.rationale)
        with self.assertRaisesRegex(ValueError, "lowercase"):
            f.load_head(self.head_path, "X"*64, self.plan, self.rationale)
        for raw in ('{"schema":"a","schema":"b"}', '{"status":NaN}', '[]'):
            self.head_path.write_text(raw, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Invalid numeric head JSON"):
                self.load()
        self.head_path.write_bytes(b"x" * (f.MAX_JSON + 1))
        with self.assertRaisesRegex(ValueError, "file size"):
            self.load()

    def test_bad_tensor_values_shapes_and_scale(self):
        for key, index, val in [
            ("mean", 0, True), ("mean", 0, "1"), ("mean", 0, 1e20),
            ("scale", 0, 0), ("scale", 0, -1), ("scale", 0, 1e-20),
            ("intercept", 0, float("inf")), ("coef", 0, [0.0]),
            ("coef", 0, [0.0] * (f.FEATURES + 1)),
        ]:
            with self.subTest(key=key, val_type=type(val)):
                p = self.payload(); p[key][index] = val
                self.write_head(p)
                with self.assertRaises(ValueError):
                    self.load()
        p = self.payload(); p["mean"] = [0.0] * (f.FEATURES - 1)
        self.write_head(p)
        with self.assertRaises(ValueError):
            self.load()

    def test_feature_validation_and_top_k(self):
        h = self.load()
        for bad in (np.zeros((1, f.FEATURES)), np.zeros(f.FEATURES-1),
                    np.full(f.FEATURES, np.nan), np.full(f.FEATURES, 1e20),
                    np.ones(f.FEATURES, dtype=bool), np.full(f.FEATURES, "0")):
            with self.assertRaises(ValueError):
                h.classify(bad)
        for k in (0, 4, True, "3"):
            with self.assertRaises(ValueError):
                h.classify(np.zeros(f.FEATURES), k)

    def test_exact_config_and_no_remote_code_config(self):
        f.validate_backbone_config(self.config_path)
        for key, val in (("model_type", "evil"), ("hidden_size", 768),
                         ("num_hidden_layers", 24), ("patch_size", 16),
                         ("image_size", 224), ("qkv_bias", 1), ("auto_map", {"x": "evil"}),
                         ("trust_remote_code", True), ("torch_dtype", "float16"),
                         ("hidden_dropout_prob", 0), ("layer_norm_eps", 1e999)):
            p = dict(f.EXPECTED_CONFIG, **{key: val})
            self.config_path.write_text(json.dumps(p), encoding="utf-8")
            with self.assertRaises(ValueError):
                f.validate_backbone_config(self.config_path)

    def test_weight_size_hash_and_no_optional_import_before_verification(self):
        self.weights.write_bytes(b"synthetic bytes, not a model")
        original_import = builtins.__import__
        def reject_optional(name, *args, **kwargs):
            if name.split(".")[0] in {"torch", "transformers", "safetensors"}:
                raise AssertionError("Optional runtime imported before valid weights")
            return original_import(name, *args, **kwargs)
        with patch("builtins.__import__", side_effect=reject_optional):
            with self.assertRaisesRegex(ValueError, "safetensors size or SHA-256 mismatch"):
                f.load_backbone(self.weights, self.config_path)
        raw = b"synthetic-only"
        self.weights.write_bytes(raw)
        with patch.object(f, "BACKBONE_BYTES", len(raw)), \
                patch.object(f, "BACKBONE_SHA256", hashlib.sha256(raw).hexdigest()):
            self.assertEqual(f.verify_backbone_bytes(self.weights), raw)
            self.weights.write_bytes(b"x" * len(raw))
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                f.verify_backbone_bytes(self.weights)

    def test_optional_runtime_missing_is_explicit_after_mock_integrity(self):
        raw = b"synthetic-only-placeholder"
        self.weights.write_bytes(raw)
        original_import = builtins.__import__
        def missing_runtime(name, *args, **kwargs):
            if name == "torch":
                raise ImportError("PRIVATE_RUNTIME_PATH")
            return original_import(name, *args, **kwargs)
        with patch.object(f, "BACKBONE_BYTES", len(raw)), \
                patch.object(f, "BACKBONE_SHA256", hashlib.sha256(raw).hexdigest()), \
                patch("builtins.__import__", side_effect=missing_runtime):
            with self.assertRaisesRegex(ValueError, "no automatic installation") as caught:
                f.load_backbone(self.weights, self.config_path)
        self.assertNotIn("PRIVATE_RUNTIME_PATH", str(caught.exception))

    def test_exif_orientation_applied_before_letterbox(self):
        jpg = self.root / "PRIVATE_ORIENTED.jpg"
        exif = Image.Exif()
        exif[274] = 6
        Image.new("RGB", (30, 60), (30, 50, 90)).save(jpg, exif=exif)
        self.assertEqual(f._decode_rgb(jpg).size, (60, 30))
        self.assertEqual(f.preprocess_image(jpg).shape, (1, 3, 224, 224))

    def test_hidden_alpha_and_rgb_trns_pixels_blocked(self):
        rgba=Image.new("RGBA",(2,1))
        rgba.putdata([(250,1,2,0),(3,4,5,255)])
        # A blind convert("RGB") would expose the fully hidden first pixel.
        self.assertEqual(rgba.convert("RGB").getpixel((0,0)),(250,1,2))
        for image,options in ((rgba,{}),(Image.new("RGBA",(2,1),(1,2,3,255)),{}),
                              (Image.new("LA",(2,1),(90,0)),{}),
                              (Image.new("RGB",(2,1),(250,1,2)),{"transparency":(250,1,2)}),
                              (Image.new("P",(2,1)),{})):
            stream=io.BytesIO();image.save(stream,format="PNG",**options)
            with self.subTest(mode=image.mode,options=options):
                with self.assertRaises(f.NasoFieldError):
                    f.preprocess_image_bytes(stream.getvalue())
        opaque=Image.new("RGB",(2,1),(250,1,2));stream=io.BytesIO();opaque.save(stream,format="PNG")
        self.assertEqual(f._decode_rgb_bytes(stream.getvalue()).getpixel((0,0)),(250,1,2))

    def test_invalid_exif_and_warnings_do_not_leak_metadata(self):
        jpg=self.root/"PRIVATE_INVALID_ORIENTATION.jpg"
        exif=Image.Exif();exif[274]=9
        Image.new("RGB",(12,8),(1,2,3)).save(jpg,exif=exif)
        with self.assertRaises(f.NasoFieldError):
            f.preprocess_image(jpg)
        def malformed(_):
            warnings.warn("PRIVATE_SYNTHETIC_METADATA_WARNING",UserWarning)
        with warnings.catch_warnings(record=True) as captured, patch.object(f.ImageOps,"exif_transpose",side_effect=malformed):
            with self.assertRaises(f.NasoFieldError) as error:
                f.preprocess_image(self.image_path)
        self.assertEqual(captured,[])
        self.assertNotIn("PRIVATE_",str(error.exception))

    def test_letterbox_preserves_synthetic_extremities_and_padding(self):
        # Extremely wide, different ends; no crop or stretch to square.
        img = Image.new("RGB", (224, 56), (0, 0, 0))
        img.paste((255, 0, 0), (0, 0, 20, 56))
        img.paste((0, 0, 255), (204, 0, 224, 56))
        img.save(self.image_path)
        x = f.preprocess_image(self.image_path)
        self.assertEqual(x.shape, (1, 3, 224, 224))
        self.assertEqual(x.dtype, np.float32)
        self.assertTrue(np.isfinite(x).all())
        self.assertTrue(np.array_equal(f.preprocess_image(self.image_path), x))
        self.assertGreater(float(x[0, 0, 112, 0]), 2)
        self.assertGreater(float(x[0, 2, 112, 223]), 2)
        expected = (np.array(f.FILL, dtype=np.float32)/255 - f.MEAN)/f.STD
        np.testing.assert_allclose(x[0, :, 0, 0], expected, atol=1e-6)

    def test_image_size_format_and_animation_limits(self):
        self.image_path.write_bytes(b"not an image")
        with self.assertRaises(ValueError):
            f.preprocess_image(self.image_path)
        Image.new("RGB", (30, 30)).save(self.image_path)
        with patch.object(f, "MAX_IMAGE_PIXELS", 400):
            with self.assertRaises(ValueError):
                f.preprocess_image(self.image_path)
        with patch.object(f, "MAX_IMAGE_BYTES", 10):
            with self.assertRaises(ValueError):
                f.preprocess_image(self.image_path)
        gif = self.root/"PRIVATE.gif"
        Image.new("RGB",(10,10)).save(gif)
        with self.assertRaises(ValueError):
            f.preprocess_image(gif)
        Image.new("RGB",(10,10),(255,0,0)).save(
            self.image_path,save_all=True,append_images=[Image.new("RGB",(10,10),(0,0,255))])
        with self.assertRaises(ValueError):
            f.preprocess_image(self.image_path)

    def test_cli_local_failure_and_no_private_paths(self):
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/"src"),
                   PYTHONDONTWRITEBYTECODE="1")
        args = ["--head", str(self.head_path), "--head-sha256", digest(self.head_path),
                "--plan", str(self.plan), "--rationale", str(self.rationale),
                "--backbone", str(self.weights), "--backbone-config", str(self.config_path),
                "--image", str(self.image_path)]
        for prefix in ([sys.executable,"-m","finder_audit.naso_field_head"],
                       [sys.executable,"-m","finder_audit","naso-field-head"]):
            proc = subprocess.run(prefix+args, env=env, capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("Missing or unreadable pinned safetensors weights local file", proc.stderr)
            self.assertEqual(proc.stdout, "")
            self.assertNotIn(str(self.root), proc.stderr)
            self.assertNotIn("PRIVATE_", proc.stderr)
            proc = subprocess.run(prefix+args+["--top-k","99"], env=env,
                                  capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode, 2)
            self.assertIn("Invalid top-k", proc.stderr)
            self.assertNotIn(str(self.root), proc.stderr)


if __name__ == "__main__":
    unittest.main()
