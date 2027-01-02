"""Synthetic checks for the retrospective geometry screen, not fish truth."""
import unittest

from experiments.fish_part_association_geometry import evaluate, parse_labels


class FishPartAssociationGeometryTests(unittest.TestCase):
    def test_rounding_and_reject_bad_boxes(self):
        labels, clipped = parse_labels(b'0 0.100000 0.5 0.200001 0.1\n1 0.8 0.5 0.1 0.1\n2 0.5 0.5 0.8 0.3')
        self.assertEqual(clipped, 1)
        self.assertEqual(labels[0][0][0], 0)
        for bad in (b'3 0.5 0.5 0.1 0.1', b'0 nan 0.5 0.1 0.1', b'0 0.5 0.5 -1 0.1', b'0 0.05 0.5 0.2 0.1'):
            with self.assertRaises(ValueError):
                parse_labels(bad)

    def test_center_ambiguity_removed_by_containment(self):
        bodies=[(.1,.3,.9,.6)]
        heads=[(.12,.36,.23,.54)]
        tails=[(.75,.35,.89,.55),(.6,.05,.8,.8)]
        counts=evaluate(heads,tails,bodies,(1000,500))
        self.assertEqual((counts['A_unique'],counts['B_unique'],counts['C_conservative']), (0,1,1))

    def test_shared_part_not_certified(self):
        bodies=[(.1,.1,.8,.75),(.3,.25,.98,.9)]
        heads=[(.11,.15,.2,.23),(.86,.8,.95,.88)]
        tails=[(.5,.4,.65,.55)]
        counts=evaluate(heads,tails,bodies,(1000,1000))
        self.assertEqual(counts['B_unique'],2)
        self.assertEqual(counts['B_shared_part'],2)
        self.assertEqual(counts['C_conservative'],0)

    def test_distinct_regional_parts_still_not_proof(self):
        # Close centers are refused even though the candidate is unique.
        counts=evaluate([(.2,.2,.3,.3)],[(.31,.2,.4,.3)],[(.1,.1,.9,.9)],(100,100))
        self.assertEqual(counts['B_unique'],1)
        self.assertEqual(counts['B_close_centers'],1)
        self.assertEqual(counts['C_conservative'],0)


if __name__=='__main__':
    unittest.main()
