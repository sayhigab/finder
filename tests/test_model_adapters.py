import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from finder_audit.model_adapters import ModelConfig


def config_dict():
    return {"labels": ["red", "blue"], "image_size": [4, 6], "mean": [0, 0, 0],
            "std": [1, 1, 1], "output": "logits"}


class ConfigTests(unittest.TestCase):
    def load(self, data):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "config.json"
            path.write_text(json.dumps(data))
            return ModelConfig.load(path)

    def test_rgb_nchw_and_preprocessing(self):
        cfg = self.load({**config_dict(), "mean": [0.5, 0.0, 0.0], "std": [0.5, 1, 1]})
        actual = cfg.preprocess(Image.new("RGB", (9, 3), (255, 128, 0)))
        self.assertEqual(actual.shape, (1, 3, 4, 6))
        self.assertEqual(actual.dtype, np.float32)
        self.assertTrue(actual.flags.c_contiguous)
        np.testing.assert_allclose(actual[0, :, 0, 0], [1, 128/255, 0], atol=1e-6)

    def test_logits_softmax_is_stable(self):
        cfg = self.load(config_dict())
        label, confidence, probs = cfg.decode(np.array([[10000, 9999]], dtype=np.float32))
        self.assertEqual(label, "red")
        self.assertAlmostEqual(confidence, 0.7310585786)
        self.assertAlmostEqual(sum(probs.values()), 1)

    def test_probabilities_not_softmaxed_twice(self):
        cfg = self.load({**config_dict(), "output": "probabilities"})
        self.assertAlmostEqual(cfg.decode(np.array([[0.25, 0.75]]))[1], 0.75)
        for bad in (np.array([[0.5, 0.7]]), np.array([[-0.1, 1.1]])):
            with self.assertRaises(ValueError):
                cfg.decode(bad)

    def test_rejects_invalid_output(self):
        cfg = self.load(config_dict())
        for bad in (np.array([1., 2.]), np.array([[1., 2., 3.]]),
                    np.array([[1, 2]]), np.array([[np.nan, 2]])):
            with self.subTest(output=bad), self.assertRaises(ValueError):
                cfg.decode(bad)

    def test_strict_config(self):
        for patch in ({"labels": ["red", "red"]}, {"labels": ["", "blue"]},
                      {"image_size": [False, 6]}, {"image_size": [0, 6]},
                      {"mean": [0, 0, float("nan")]}, {"std": [1, 0, 1]},
                      {"output": "automatic"}, {"unexpected": True}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                self.load({**config_dict(), **patch})

    def test_duplicate_json_keys_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            p.write_text('{"labels": [], "labels": []}')
            with self.assertRaises(ValueError):
                ModelConfig.load(p)
