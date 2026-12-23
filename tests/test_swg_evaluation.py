from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    import evaluate_swg as swg
finally:
    sys.path.pop(0)


class SWGEvaluationTests(unittest.TestCase):
    def test_review_required_and_duplicate_blocks(self):
        pre = {"manifest_sha256": "abc"}
        review = {"manifest_sha256": "abc", "review_completed_before_predictions": True,
                  "search_complete": True, "candidate_count": 2,
                  "selected_review_pairs": [{"first_sample": 1, "second_sample": 2}],
                  "decisions": [{"pair": 1, "decision": "uncertain"}],
                  "reviewed_candidate_count": 1, "unreviewed_candidate_count": 1}
        self.assertEqual(swg.verify_review(pre, review)["decisions"], {"uncertain": 1})
        with self.assertRaises(ValueError):
            swg.verify_review(pre, {**review, "search_complete": False})
        with self.assertRaises(ValueError):
            swg.verify_review(pre, {**review, "manifest_sha256": "changed"})
        with self.assertRaisesRegex(ValueError, "Confirmed duplicate"):
            swg.verify_review(pre, {**review, "decisions": [{"pair": 1, "decision": "duplicate"}]})

    def test_matching_support_excludes_unavailable_control(self):
        def pred(label, p):
            return {"label": label, "class_probabilities": {"a": p, "b": 1-p}}
        row = {"label": "a", "predictions": {
            "original": pred("a", .9), "foreground_masked": pred("b", .2),
            "random_background_masked": pred("a", .8)}}
        missing = {"label": "b", "predictions": {
            "original": pred("a", .6), "foreground_masked": pred("b", .3)}}
        result = swg.matched_control([row, missing])
        self.assertEqual(result["n"], 1)
        self.assertEqual(result["foreground_minus_control_accuracy_drop"], 1)
        self.assertAlmostEqual(result["foreground_true_class_score_drop"], .7)
        self.assertAlmostEqual(result["same_area_control_true_class_score_drop"], .1)
        self.assertEqual(swg.matched_control([missing]), {"n": 0})

    def test_fit_only_uses_training_and_emits_all_class_scores(self):
        from types import SimpleNamespace
        samples = [SimpleNamespace(split=split, label=label, value=value)
                   for split, label, value in [
                       ("train", "a", 0.), ("train", "a", .1),
                       ("train", "b", 1.), ("train", "b", .9),
                       ("test", "b", 100.)]]
        accessed = []
        def fake_image(s):
            accessed.append(s.split)
            return s.value
        feature = lambda n: np.array([n], dtype=float)
        with patch.object(swg, "image", fake_image):
            predictor = swg.fit_predictor(samples, feature, standardize=True)
        self.assertEqual(accessed, ["train"]*4)
        label, confidence, scores = predictor(.95)
        self.assertEqual(label, "b")
        self.assertEqual(set(scores), {"a", "b"})
        self.assertAlmostEqual(sum(scores.values()), 1)
        self.assertEqual(confidence, scores[label])
