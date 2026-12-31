"""Synthetic-only checks; no external model or photo needed."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from PIL import Image
from experiments import fish_xfeat_copy_compare as x


class XFeatCopy(unittest.TestCase):
    def test_predeclared_union_preserves_each_method(self):
        base={"hash_original":False,"hash_transform":False,"sift":False,"sift_with_mirror":True}
        result=x.union_out(base,(False,False))
        self.assertTrue(result["hash_sift_union"])
        self.assertFalse(result["hash_xfeat_union"])
        self.assertTrue(result["all_union"])
        base["sift_with_mirror"]=False
        result=x.union_out(base,(False,True))
        self.assertFalse(result["hash_sift_union"])
        self.assertTrue(result["hash_xfeat_union"])
        self.assertTrue(result["all_union"])

    def test_exact_same_geometry_and_explicit_mirror(self):
        with patch.object(x.g,"match_features",side_effect=[None,None,{"inliers":8}]) as match:
            self.assertEqual(x.geometry_pair([1,2],[3,4],None,None),(False,True))
        self.assertEqual([c.args[:2] for c in match.call_args_list],[(1,3),(1,4),(2,3)])

    def test_small_image_featureless(self):
        result=x.xfeat_view(Image.new("RGB",(30,20)),None,None)
        self.assertIsNone(result.descriptors)
        self.assertEqual(result.size,(30,20))
        self.assertEqual(result.points.shape,(0,2))


if __name__=="__main__":
    unittest.main()
