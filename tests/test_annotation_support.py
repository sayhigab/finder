import json
import unittest

from finder_audit.annotation_support import summarize_annotation_support


class AnnotationSupportTests(unittest.TestCase):
    def test_sequence_support_deduplicates_and_separates_scope(self):
        # Same declared sequence/category repeated on two frames, plus a
        # second category only present as an explicit frame-level annotation.
        labels = [("a", "sequence", 1), ("b", "sequence", 1),
                  ("a", "sequence", 1), ("b", "image", 2),
                  ("c", "sequence", 3), ("d", "unspecified", 4),
                  ("e", "sequence", 3), ("f", "sequence", 2)]
        sequences = {"a": "seq1", "b": "seq1", "c": None, "d": "seq2",
                     "e": "seq3", "f": "seq1"}
        locations = {"a": "site1", "b": "site1", "c": None, "d": "site2",
                     "e": "site2", "f": "site1"}
        assignments = {"a": "train", "b": "test", "c": "test",
                       "d": "validation", "e": "validation", "f": "test"}
        result = summarize_annotation_support(labels,sequences,locations,assignments)
        scopes = result["support_by_annotation_scope"]
        self.assertEqual(scopes["sequence"]["image_record_support"]["category_unit_pairs"],5)
        self.assertEqual(scopes["sequence"]["declared_sequence_support"]["category_unit_pairs"],3)
        self.assertEqual(scopes["image"]["categories"],1)
        self.assertEqual(scopes["unspecified"]["categories"],1)
        self.assertEqual(result["records_with_sequence_labels_but_no_sequence_id"],1)
        self.assertEqual(result["sequences_with_different_sequence_label_sets_across_labeled_records"],1)
        self.assertEqual(result["sequences_with_sequence_labels_on_multiple_records"],1)
        self.assertEqual(result["split_coverage"]["sequence"]["test"]["categories_absent_from_train_in_same_scope"],2)
        self.assertEqual(result["split_coverage"]["image"]["test"]["categories_absent_from_train_in_same_scope"],1)
        self.assertNotIn("seq1",json.dumps(result))
        self.assertNotIn("site1",json.dumps(result))
        self.assertEqual(result,summarize_annotation_support(list(reversed(labels)),sequences,locations,assignments))

    def test_unknown_ids_and_empty_scopes_not_invented(self):
        r = summarize_annotation_support([("a","sequence",1)],{"a":None},{"a":None})
        scope = r["support_by_annotation_scope"]["sequence"]
        self.assertEqual(scope["declared_sequence_support"]["categories_without_known_unit"],1)
        self.assertEqual(scope["declared_location_support"]["category_unit_pairs"],0)
        self.assertIsNone(r["support_by_annotation_scope"]["image"]["image_record_support"]["median_units_per_category"])
        self.assertIsNone(r["split_coverage"])
