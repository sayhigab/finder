"""Class-balanced support must reveal collapse hidden by ordinary accuracy."""
import unittest
from unittest.mock import patch
from finder_audit.paired_class_support import paired_class_support


class ClassSupportTests(unittest.TestCase):
    def test_majority_collapse(self):
        rows=[("major","major","major")]*80+[("minor","minor","major")]*10+[("minor","major","major")]*10
        r=paired_class_support(rows)
        self.assertEqual(r["events"],100)
        self.assertEqual(r["majority_baseline_accuracy"],.8)
        self.assertEqual(r["first_balanced_accuracy"],.75)
        self.assertEqual(r["second_balanced_accuracy"],.5)
        self.assertEqual(r["balanced_accuracy_difference"],-.25)
        self.assertTrue(r["second_single_prediction_on_multiclass_truth"])
        self.assertFalse(r["first_single_prediction_on_multiclass_truth"])
        self.assertEqual(r["second_unpredicted_truth_classes"],1)
        self.assertEqual(r["second_largest_prediction_share"],1)
        self.assertEqual(r["class_results"][1]["first_only_correct"],10)
        self.assertEqual(r,paired_class_support(reversed(rows)))
        self.assertNotIn("minor",str(r));self.assertNotIn("major'",str(r))

    def test_unknown_prediction_and_single_truth(self):
        r=paired_class_support([("truth","outside","truth")]*2)
        self.assertEqual(r["first_balanced_accuracy"],0)
        self.assertEqual(r["first_outside_truth_events"],2)
        self.assertEqual(r["first_unpredicted_truth_classes"],1)
        self.assertFalse(r["first_single_prediction_on_multiclass_truth"])
        r=paired_class_support([("x","outside","y"),("y","outside","Y")])
        self.assertEqual(r["first_outside_truth_events"],2)
        self.assertEqual(r["second_outside_truth_events"],1)
        self.assertTrue(r["first_single_prediction_on_multiclass_truth"])

    def test_bounds_and_malformed(self):
        for rows in ([],[("a","", "b")],[("a",None,"b")]):
            with self.assertRaises(ValueError):paired_class_support(rows)
        with patch("finder_audit.paired_class_support.MAX_CLASSES",1):
            with self.assertRaisesRegex(ValueError,"truth classes"):
                paired_class_support([("a","b","c"),("b","b","c")])
        with patch("finder_audit.paired_class_support.MAX_EVENTS",1):
            with self.assertRaisesRegex(ValueError,"events"):
                paired_class_support([("a","b","c")]*2)
