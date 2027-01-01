import unittest
import numpy as np
from finder_audit.coral_morphometry_preflight import concordance, procrustes_distance, summarize, ratio_integrity


class MorphometryPreflightTests(unittest.TestCase):
    def test_distance_rotation_translation_scale_only(self):
        shape = np.array([[0.,0.], [1.,0.], [2.,1.], [0.,3.]])
        rotation = np.array([[0.,-1.],[1.,0.]])
        self.assertAlmostEqual(procrustes_distance(shape, 4 * shape @ rotation + 7), 0.)
        self.assertGreater(procrustes_distance(shape, shape * [-1., 1.]), .1)
        with self.assertRaises(ValueError):
            procrustes_distance(shape, np.zeros_like(shape))

    def test_pair_concordance(self):
        self.assertEqual(concordance([1], [2]), 1.)
        self.assertEqual(concordance([2], [1]), 0.)
        self.assertEqual(concordance([1, 2], [2, 3]), .875)
        self.assertIsNone(concordance([], [2]))

    def test_support_and_invalid_input(self):
        shape = np.column_stack([np.arange(12), np.arange(12)**2]).astype(float)
        rows = [(str(i), taxon, np.arange(13) + i, shape + i) for i,taxon in enumerate(
            ["Acanthurus alpha", "Acanthurus alpha", "Acanthurus beta", "Naso alpha"])]
        report = summarize(rows)
        self.assertEqual(report['all_acanthuridae_genus']['same_label_pairs'], 3)
        self.assertEqual(report['acanthurus_species']['same_label_pairs'], 1)
        self.assertEqual(report['acanthurus_species']['different_label_pairs'], 2)
        self.assertIsNone(report['naso_species']['representations']['all_13_ratios']['distance_order_concordance'])
        self.assertEqual(report, summarize(list(reversed(rows))))
        with self.assertRaises(ValueError):
            summarize(rows + rows[:1])

    def test_source_ratio_definition_not_silently_corrected(self):
        matrix = np.full((4, 13), .5)
        matrix[:, [1, 2, 3, 11]] = [12, 3, 40, 9]
        original = matrix.copy()
        check = ratio_integrity(matrix)
        self.assertEqual(check['caudal_fl_outside_positive_unit_ratio'], 4)
        self.assertEqual(check['all_integer_columns'], ['CaudalAR', 'CaudalFL', 'CaudalPT', 'PectoAR'])
        self.assertTrue(check['full_13_biological_interpretation_blocked'])
        self.assertFalse(check['body_head_5_blocked_by_these_checks'])
        self.assertFalse(check['corrected_values_inferred'])
        np.testing.assert_array_equal(matrix, original)
