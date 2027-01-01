import unittest
from experiments.acanthurus_mata_documentary_controls import overlaps, union, source_credit


class MataControlReviewTest(unittest.TestCase):
    def test_reader_union_conservative_marker_separation(self):
        focal=union((62,110,624,306),(62,111,623,305))
        self.assertEqual(focal,(62,110,624,306))
        mark=union((18,17,49,51),(19,18,47,49))
        self.assertFalse(overlaps(focal,mark))
        self.assertTrue(overlaps(focal,(1,1,62,110)))

    def test_diacritics_in_credit_filter(self):
        self.assertIn('estape',source_credit('Allison Morgan-Estapé'))
        self.assertNotIn('estape',source_credit('Different person'))
