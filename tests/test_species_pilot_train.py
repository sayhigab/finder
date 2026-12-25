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

    def test_review_support_cannot_be_rescued_by_guessing(self):
        from finder_audit.species_engine import LABELS
        from species_pilot_selection import UNKNOWN
        from species_pilot_train import retained_indices
        rows = []
        for split, n in (("train", 24), ("val", 4), ("test", 6)):
            for label in LABELS:
                rows.extend({"split": split, "label": label} for _ in range(n))
            if split != "train":
                for label in UNKNOWN[split]:
                    rows.extend({"split": split, "label": label} for _ in range(6))
                rows.extend({"split": split, "label": "empty"} for _ in range(12))
        decisions = ["visible_empty_no_person" if r["label"] == "empty"
                     else "visible_annotated_animal_no_person" for r in rows]
        self.assertEqual(retained_indices(rows, decisions), list(range(len(rows))))
        bad = decisions.copy()
        bad[144] = "possible_label_mismatch"
        with self.assertRaisesRegex(ValueError, "Reviewed val minimum failed"):
            retained_indices(rows, bad)
        with self.assertRaisesRegex(ValueError, "Reviewed train minimum failed"):
            retained_indices(rows, decisions, [(1,145)], ["uncertain"])
        with self.assertRaises(ValueError):
            retained_indices(rows, decisions, [(1,2)], ["distinct_visible_content"])
