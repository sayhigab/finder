import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from finder_audit import naso_field_head as h
from finder_audit import source_photo_dino_export as e
from finder_audit import source_photo_dino_onnx as o


class DinoPublicExportTests(unittest.TestCase):
    def test_synthetic_fixed_deterministic_inputs_and_parity(self):
        a, b = e.synthetic_inputs()
        self.assertEqual(a.shape, o.INPUT_SHAPE)
        self.assertEqual(b.shape, o.INPUT_SHAPE)
        self.assertEqual(a.dtype, np.float32)
        self.assertTrue(np.array_equal(b, e.synthetic_inputs()[1]))
        self.assertEqual(float(b.min()), -1)
        self.assertEqual(float(b.max()), 1)
        ref = np.ones(o.TOKEN_SHAPE, dtype=np.float32)
        self.assertEqual(e.parity(ref, ref)["max_abs_all_tokens"], 0)
        for bad in (ref[:, :-1], ref.astype(np.float64), ref + np.float32(.01),
                    np.zeros_like(ref), np.full_like(ref, np.nan)):
            with self.subTest(shape=bad.shape, dtype=str(bad.dtype)), self.assertRaises(h.NasoFieldError):
                e.parity(ref, bad)

    def test_weight_config_pins_before_optional_import_and_no_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "config.json"
            weights = root / "weights.safetensors"
            output = root / "graph.onnx"
            weights.write_bytes(b"not model")
            config.write_bytes(b"not config")
            with patch.dict(sys.modules, {name: None for name in e.VERSIONS}):
                with self.assertRaisesRegex(h.NasoFieldError, "config digest"):
                    e.run(weights, config, output, o.USAGE)
                good_config = json.dumps(h.EXPECTED_CONFIG).encode()
                config.write_bytes(good_config)
                with patch.object(e.q, "CONFIG_SHA256", hashlib.sha256(good_config).hexdigest()):
                    with self.assertRaisesRegex(h.NasoFieldError, "safetensors size or SHA-256"):
                        e.run(weights, config, output, o.USAGE)
                self.assertFalse(output.exists())
                self.assertEqual(sorted(p.name for p in root.iterdir()), ["config.json", "weights.safetensors"])

    def test_exclusive_atomic_graph_publication_and_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root / "result.onnx"
            scratch = root / "scratch"
            scratch.mkdir()
            raw = b"test fixture rather than any model weights"
            with patch.object(o, "GRAPH_BYTES", len(raw)), patch.object(o, "GRAPH_SHA256", hashlib.sha256(raw).hexdigest()):
                with self.assertRaisesRegex(h.NasoFieldError, "previously checked"):
                    e.publish_verified(b"wrong", scratch, output)
                self.assertFalse(output.exists())
                e.publish_verified(raw, scratch, e.output_destination(output))
                self.assertEqual(output.read_bytes(), raw)
                with self.assertRaises(h.NasoFieldError):
                    e.output_destination(output)
                # Simulate the output appearing after the initial check.
                other_tmp = root / "other"
                other_tmp.mkdir()
                with self.assertRaises(FileExistsError):
                    e.publish_verified(raw, other_tmp, output)
                self.assertEqual(output.read_bytes(), raw)
                with self.assertRaises(h.NasoFieldError):
                    e.output_destination(root / "missing-directory" / "graph.onnx")

    def test_unapproved_usage_and_graph_digest_contract(self):
        with self.assertRaisesRegex(h.NasoFieldError, "development-only"):
            e.run("no-input", "no-input", "no-output", "production")
        with self.assertRaisesRegex(h.NasoFieldError, "previously checked"):
            e.check_graph_bytes(b"unknown")
