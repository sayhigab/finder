from pathlib import Path
import sys
import unittest
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    from karoo_position_evaluate import verify_original_baseline, evaluate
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
