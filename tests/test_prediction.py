import unittest
from finder_audit.prediction import normalize_prediction,fixed_target_drop

class PredictionTests(unittest.TestCase):
    def test_label_flip_compares_same_true_class(self):
        original=normalize_prediction(("cat",.9,{"cat":.9,"dog":.1}))
        masked=normalize_prediction(("dog",.9,{"cat":.1,"dog":.9}))
        row={"label":"cat","predictions":{"original":original,"masked":masked}}
        self.assertAlmostEqual(fixed_target_drop([row],"masked")["mean_drop"],.8)
        self.assertEqual(fixed_target_drop([row],"masked")["n"],1)

    def test_missing_or_mismatched_scores_are_not_inferred(self):
        original=normalize_prediction(("cat",.9,{"cat":.9,"dog":.1}))
        partial=normalize_prediction(("cat",.8))
        different=normalize_prediction(("cat",.8,{"cat":.8,"bird":.2}))
        for pred in (partial,different):
            row={"label":"cat","predictions":{"original":original,"masked":pred}}
            self.assertEqual(fixed_target_drop([row],"masked"),{"n":0,"mean_drop":None})

    def test_invalid_distribution(self):
        for value in (("cat",.9,{"cat":.9,"dog":.3}),("cat",.9,{"cat":.4,"dog":.6}),
                      ("cat",.4,{"cat":.4,"dog":.6}),("cat",.9,{"cat":.9,"dog":float("nan")})):
            with self.assertRaises(ValueError): normalize_prediction(value)

    def test_legacy_pair(self):
        self.assertEqual(normalize_prediction(("cat",.8)),{"label":"cat","confidence":.8})
