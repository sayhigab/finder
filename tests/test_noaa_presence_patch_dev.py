"""Synthetic patch geometry and fixed weighting contracts."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_patch_dev as p

class PatchTests(unittest.TestCase):
    def test_letterbox_excludes_padding_and_box_centers(self):
        valid,positive=p.patch_geometry(640,480,[(160,120,320,240)])
        self.assertEqual(len(valid),192)
        self.assertEqual(len(positive),48)
        self.assertTrue(set(positive)<=set(valid))
    def test_empty_box_has_no_positives(self):
        valid,positive=p.patch_geometry(640,480,[])
        self.assertGreater(len(valid),0)
        self.assertEqual(positive,[])
    def test_weighted_logistic(self):
        x=np.array([[0.],[1.],[0.],[1.]])
        w,b,fit=p.fitting(x,[0,1,0,1],[.25]*4)
        self.assertGreater(w[0],0)
        self.assertLessEqual(fit["final_objective"],fit["initial_objective"])
