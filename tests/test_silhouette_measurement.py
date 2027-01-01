import unittest
from fractions import Fraction as F
from finder_audit.silhouette_measurement import ratios, ideal_axis_scale, aspect_overlap_pairs
from experiments.mugil_published_geometry_replay import run


class SilhouetteMeasurementTest(unittest.TestCase):
    def test_declared_geometry_bounds(self):
        for values in ((0,10,10),(-1,10,10),(10,0,10),(101,10,10),
                       (True,10,10),(10,10.0,10)):
            with self.assertRaises(ValueError):
                ratios(*values)

    def test_definitions_and_isotropic_scaling(self):
        m = ratios(60, 20, 5)
        self.assertEqual(m, {"bounding_box_fill": F(3,5),
            "horizontal_vertical_aspect": F(4),
            "area_over_horizontal_extent_squared": F(3,20)})
        self.assertEqual(ratios(60*9,20*3,5*3),m)
        self.assertEqual(ideal_axis_scale(m,F(1)),m)

    def test_ideal_anisotropy_is_not_isotropic(self):
        m = ratios(60,20,5)
        scaled = ideal_axis_scale(m,F(2))
        self.assertEqual(scaled,ratios(120,40,5))
        self.assertEqual(scaled["bounding_box_fill"],m["bounding_box_fill"])
        for x in (F(0),F(-1),1.0):
            with self.assertRaises(ValueError):
                ideal_axis_scale(m,x)

    def test_pair_boundary_and_invalid_bounds(self):
        aspects = {"a":F(2), "b":F(3), "c":F(8)}
        self.assertEqual(aspect_overlap_pairs(aspects,F(1,5)),[("a","b")])
        self.assertEqual(aspect_overlap_pairs(aspects,F(19,100)),[])
        for p in (F(-1),F(1),0.05):
            with self.assertRaises(ValueError):
                aspect_overlap_pairs(aspects,p)

    def test_public_measurement_replay_abstains(self):
        out = run()
        self.assertEqual(out["reported_rows"],4)
        self.assertTrue(out["all_published_geometry_matches_2dp"])
        self.assertEqual(out["status"],"abstain")
        self.assertIsNone(out["identified_taxon"])
        self.assertFalse(out["model_eligible"])
        self.assertFalse(out["inference_eligible"])
        self.assertFalse(out["independence_certified"])
        self.assertIsNone(out["supported_taxonomic_rank"])
        self.assertFalse(out["scientific_validation"])
        self.assertEqual(out["photographs_acquired"],0)
        self.assertFalse(out["texture_recomputed"])
        self.assertFalse(out["individuals_or_independent_groups_certified"])
        self.assertEqual(out["observed_numeric_order_descending"]["horizontal_vertical_aspect"],
            ["Mugil incilis","Mugil brevirostris","Mugil curema","Mugil liza"])
