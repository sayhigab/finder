from pathlib import Path
import sys
import unittest
import tempfile
from unittest.mock import patch
import copy
from PIL import Image
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    from karoo_position_evaluate import (verify_original_baseline, evaluate,
        compare_scopes, read_cropped_comparator, whole_frame_baseline)
    from evaluate_swg import whole_frame_transform, frozen_feature
except ModuleNotFoundError as error:
    if error.name != "sklearn":
        raise
    verify_original_baseline = None


@unittest.skipIf(verify_original_baseline is None, "Requires demo dependencies")
class KarooPositionExperimentTests(unittest.TestCase):
    def setUp(self):
        self.model = SimpleNamespace(classes_=np.array(["a", "b"]))
        self.labels = np.array(["a", "b"] * 3)
        self.events = [{"split": split} for split in
                       ("train", "seen_test", "heldout_test") for _ in range(2)]
        self.probabilities = np.array([[.8, .2], [.8, .2]] * 3)
        metric = {"event_accuracy": .5, "confusion_cells": [
            {"actual_index": 0, "predicted_index": 0, "events": 1},
            {"actual_index": 1, "predicted_index": 0, "events": 1}]}
        summaries = {split: {"alternative_mean_frame_probabilities": metric}
                     for split in ("train", "seen_test", "heldout_test")}
        self.published = {"models": {"resnet50_frozen": summaries, "raw_pixels": summaries}}

    def test_reproduce_all_splits(self):
        self.assertEqual(verify_original_baseline(
            self.model, self.probabilities, self.labels, self.events,
            self.published, "resnet50_frozen"),
            {"train": .5, "seen_test": .5, "heldout_test": .5})

    def test_equal_accuracy_different_confusion_rejected(self):
        changed = self.probabilities.copy()
        changed[2:4] = [[.2, .8], [.2, .8]]
        with self.assertRaises(AssertionError):
            verify_original_baseline(self.model, changed, self.labels,
                                     self.events, self.published, "resnet50_frozen")

    def test_raw_legacy_accuracy_control_unchanged(self):
        changed = self.probabilities.copy()
        changed[2:4] = [[.2, .8], [.2, .8]]
        self.assertEqual(verify_original_baseline(
            self.model, changed, self.labels, self.events,
            self.published, "raw_pixels")["seen_test"], .5)

    def test_unregistered_model_rejected_before_read(self):
        with self.assertRaises(ValueError):
            evaluate(Path("not-a-directory"), Path("not-an-output"), "unknown")


    def test_full_frame_only_resnet(self):
        with self.assertRaises(ValueError):
            evaluate(Path("missing"), Path("missing"), whole_frame=True)
        with self.assertRaises(ValueError):
            frozen_feature("mobilenet_frozen", Path("missing"), whole_frame=True)

    def test_cropped_comparator_locked(self):
        source = Path(__file__).resolve().parents[1] / "experiments" / "KAROO_RESNET_POSITION_METRICS.json"
        self.assertEqual(read_cropped_comparator(source)["position_audit"]["test_events"], 50)
        with tempfile.TemporaryDirectory() as tmp:
            altered = Path(tmp) / "metrics.json"
            altered.write_bytes(source.read_bytes() + b" ")
            with self.assertRaises(ValueError):
                read_cropped_comparator(altered)

    def test_compare_scopes_metrics_and_support(self):
        path = Path(__file__).resolve().parents[1] / "experiments" / "KAROO_RESNET_POSITION_METRICS.json"
        original = read_cropped_comparator(path)["position_audit"]
        modified = copy.deepcopy(original)
        modified["metrics_by_scope"]["all_test"]["variants"]["left"]["event_accuracy"] = .84
        diff = compare_scopes(modified, original)
        self.assertAlmostEqual(diff["all_test"]["left"]["event_accuracy"], .10)
        self.assertEqual(diff["all_test"]["left"]["prediction_change_rate"], 0)
        modified["metrics_by_scope"]["all_test"]["events"] -= 1
        with self.assertRaises(ValueError):
            compare_scopes(modified, original)

    def test_compare_scopes_geometry_rejected(self):
        path = Path(__file__).resolve().parents[1] / "experiments" / "KAROO_RESNET_POSITION_METRICS.json"
        original = read_cropped_comparator(path)["position_audit"]
        modified = copy.deepcopy(original)
        modified["fill"] = 0
        with self.assertRaises(ValueError):
            compare_scopes(modified, original)

    def test_whole_frame_transform_preserves_edges_and_normalization(self):
        try:
            import torch
            from torchvision.models import ResNet50_Weights
            from torchvision.transforms import functional as F
        except ImportError:
            self.skipTest("Requires torchvision")
        base = ResNet50_Weights.IMAGENET1K_V2.transforms()
        pixels = np.zeros((2000, 2592, 3), dtype=np.uint8)
        pixels[:, :300, 0] = 255
        pixels[:, -300:, 1] = 255
        im = Image.fromarray(pixels)
        full = whole_frame_transform(base, im)
        self.assertEqual(tuple(full.shape), (3, 232, 300))
        # Center-crop the alternate output: it must be exactly the original transform.
        torch.testing.assert_close(F.center_crop(full, base.crop_size), base(im), rtol=0, atol=0)
        self.assertGreater(float(full[0, 116, 0]), float(full[0, 116, 150]))
        self.assertGreater(float(full[1, 116, -1]), float(full[1, 116, 150]))

    def test_whole_frame_baseline_does_not_fit_or_change_head(self):
        # Only an already fitted head's predict_proba is exposed here.
        class FixedHead:
            classes_ = np.array(["a", "b"])
            calls = 0

            def predict_proba(self, features):
                self.calls += 1
                self.assert_shape(features)
                return np.array([[.75, .25]])

            @staticmethod
            def assert_shape(features):
                if features.shape != (1, 2048):
                    raise AssertionError("Unexpected feature dimensions")
        head = FixedHead()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            image = directory / "frame.png"
            Image.new("RGB", (8, 8)).save(image)
            with patch("karoo_position_evaluate.local_path", return_value=image):
                accuracy = whole_frame_baseline(head, lambda im: np.zeros(2048),
                                                directory, self.events, self.labels)
                self.assertEqual(head.calls, 18)
                self.assertEqual(accuracy, {"train": .5, "seen_test": .5, "heldout_test": .5})
                with self.assertRaises(ValueError):
                    whole_frame_baseline(head, lambda im: np.zeros(7),
                                         directory, self.events, self.labels)
