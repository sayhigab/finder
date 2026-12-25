import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from species_pilot_train import choose_threshold


class ThresholdTests(unittest.TestCase):
    def test_no_valid_threshold_abstains(self):
        t, trials = choose_threshold(np.array([.90, .90]), np.array([.98]), np.array([.98]),
                                      np.array([True, True]))
        self.assertIsNone(t)
        self.assertFalse(any(row["passes"] for row in trials))

    def test_empty_gate_and_strict_tie(self):
        t, trials = choose_threshold(np.array([.96, .90]), np.array([.50]), np.array([.87]),
                                      np.array([True, True]))
        self.assertEqual(t, .90)
        self.assertFalse(next(row for row in trials if row["threshold"] == .85)["passes"])
