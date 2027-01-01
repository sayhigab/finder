import importlib.util
import unittest

import numpy as np
from PIL import Image, ImageDraw


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None, "Optional SciPy contour experiment")
class ControlledSilhouetteReplayTest(unittest.TestCase):
    def test_largest_component_rejects_isolated_marks(self):
        from experiments.acanthurus_controlled_silhouette_replay import component_mask, mask_ratios
        im=Image.new("RGB",(80,60),"white")
        d=ImageDraw.Draw(im)
        d.rectangle((10,20,30,39),fill=(100,50,120))
        d.rectangle((60,2,62,4),fill=(0,0,0))
        for route in ("white","border_median"):
            m=component_mask(im,route,35)
            self.assertEqual(int(np.count_nonzero(m)),21*20)
            self.assertFalse(m[3,61])
            self.assertEqual(float(mask_ratios(m)["bounding_box_fill"]),1.0)

    def test_white_empty_and_border_reference_distinguished(self):
        from experiments.acanthurus_controlled_silhouette_replay import component_mask
        im=Image.new("RGB",(60,40),(160,160,160))
        ImageDraw.Draw(im).rectangle((15,10,30,20),fill=(20,20,20))
        white=component_mask(im,"white",35)
        border=component_mask(im,"border_median",35)
        self.assertEqual(int(np.count_nonzero(white)),60*40)
        self.assertEqual(int(np.count_nonzero(border)),16*11)
        self.assertIsNone(component_mask(Image.new("RGB",(60,40),"white"),"white",35))

    def test_uncertain_marker_never_runs_automatic(self):
        from experiments.acanthurus_controlled_silhouette_replay import evaluate
        im=Image.new("RGB",(60,40),"white")
        row={"visibility":"complete","marker_near_overlap":"uncertain",
             "reason":"fixture","polygon":None}
        out=evaluate({"Q01":im},[{"Q01":row},{"Q01":row}])
        self.assertFalse(out["cases"][0]["automatic_run"])
        self.assertEqual(out["status"],"abstain")
        self.assertIsNone(out["identified_taxon"])
        self.assertFalse(out["scientific_validation"])

    def test_invalid_polygon_bounds_fail(self):
        from experiments.acanthurus_controlled_silhouette_replay import polygon_mask
        with self.assertRaises(ValueError):
            polygon_mask((60,40),[[0,0],[20,0],[20,20]])
        with self.assertRaises(ValueError):
            polygon_mask((60,40),[[60,39]]*30)

    def test_field_containment_uses_outward_box_and_no_truth(self):
        from fractions import Fraction
        from experiments.acanthurus_field_silhouette_containment_replay import outside_fraction, summarize
        mask=np.ones((10,10),dtype=bool)
        # Half-open box with outward rounding includes 6 x 6 pixels.
        v=outside_fraction(mask,[201,201,799,799])
        self.assertEqual(v,Fraction(64,100))
        self.assertIsNone(outside_fraction(np.zeros_like(mask),[0,0,1000,1000]))
        o=summarize([v,Fraction(0),None])
        self.assertEqual(o["outside_gt_5pct"],1)
        self.assertEqual(o["outside_gt_10pct"],1)
        self.assertEqual(o["empty_masks"],1)
        self.assertEqual(o["outside_fraction_median"],0.32)
