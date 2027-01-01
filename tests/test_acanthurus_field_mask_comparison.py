import importlib.util
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None, "Optional SciPy mask experiment")
class FieldMaskComparisonTest(unittest.TestCase):
    def test_remaining_population_canonical_and_no_score_selection(self):
        from experiments.acanthurus_field_mask_comparison import choose_field_rows,s
        rows={name:[{"sha256":f"{4*i+j:02d}","irrelevant_score":j}
                    for j in (1,0)] for i,name in enumerate(sorted(s.LABELS))}
        first=choose_field_rows(rows)
        rest=choose_field_rows(rows,remainder=True)
        self.assertEqual([r["sha256"] for r in first],["00","04","08","12"])
        self.assertEqual([r["sha256"] for r in rest],["01","05","09","13"])
        rows[next(iter(rows))].pop()
        with self.assertRaises(ValueError):
            choose_field_rows(rows,remainder=True)

    def test_expansion_clips_and_largest(self):
        from experiments.acanthurus_field_mask_comparison import expand,largest
        self.assertEqual(expand([1,2,41,42],(70,60)),[0,0,43,44])
        self.assertEqual(expand([1,1,69,59],(70,60)),[0,0,70,60])
        empty=np.zeros((10,10),dtype=bool)
        self.assertIsNone(largest(empty))
        empty[1:4,1:4]=True
        empty[8,8]=True
        self.assertEqual(int(np.count_nonzero(largest(empty))),9)

    def test_missing_outline_cannot_reach_either_method(self):
        from experiments import acanthurus_field_mask_comparison as m
        im=Image.new("RGB",(60,40),"white")
        a={"visibility":"indeterminate","marker_near_overlap":False,"reason":"fixture","polygon":None}
        with patch.object(m,"grabcut",side_effect=AssertionError("Unexpected algorithm")), \
                patch.object(m,"component_mask",side_effect=AssertionError("Unexpected algorithm")):
            o=m.evaluate({"Q01":(im,[1,1,30,30])},[{"Q01":a},{"Q01":a}])
        self.assertEqual(o["evaluated_cases"],0)
        self.assertEqual(o["status"],"abstain")
        self.assertIsNone(o["identified_taxon"])
        self.assertEqual(o["field_shape_descriptors_emitted"],0)

    @unittest.skipUnless(importlib.util.find_spec("cv2") is not None,"Optional OpenCV GrabCut")
    def test_grabcut_simple_fixture_never_reaches_background_edge(self):
        from experiments.acanthurus_field_mask_comparison import grabcut
        im=Image.new("RGB",(100,80),(225,225,225))
        ImageDraw.Draw(im).ellipse((30,20,60,50),fill=(30,90,120))
        m=grabcut(im,[20,10,71,61])
        self.assertTrue(m[35,45])
        self.assertFalse(m[0,0])
        self.assertEqual(m.shape,(80,100))

    def test_model_box_uses_single_mask_zero_and_correct_labels(self):
        from experiments.acanthurus_field_mask_comparison import MobileMask
        class Session:
            def run(self,names,data):
                self.assertion.assertEqual(names,["masks"])
                np.testing.assert_equal(data["point_labels"],[[2,3]])
                np.testing.assert_allclose(data["point_coords"],[[[10,20],[50,60]]])
                np.testing.assert_equal(data["orig_im_size"],[40,60])
                self.assertion.assertFalse(np.count_nonzero(data["mask_input"]))
                result=-np.ones((1,4,40,60),np.float32)
                result[0,0,5:10,5:10]=1
                result[0,1,:,:]=1
                return [result]
        sm=MobileMask.__new__(MobileMask)
        session=Session();session.assertion=self
        sm.sessions={"decoder":session}
        out=sm.mask(np.empty((1,256,64,64),np.float32),(120,80),(60,40),[5,10,25,30])
        self.assertEqual(int(np.count_nonzero(out)),25)
        self.assertTrue(out[6,6])
        self.assertFalse(out[0,0])
