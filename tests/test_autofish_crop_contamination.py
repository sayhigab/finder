import unittest
import numpy as np
try:
    import cv2  # noqa: F401
except ImportError:
    cv2=None
if cv2 is not None:
    from experiments.autofish_crop_contamination import compare_scene,raster,measure,summarize


def ann(box,poly,area=10):
    return dict(bbox=box,segmentation=poly,area=area)


@unittest.skipIf(cv2 is None,'OpenCV optional')
class AutoFishCropTests(unittest.TestCase):
    def test_disjoint_masks_no_rival(self):
        a=ann([1,1,5,5],[[1,1,6,1,6,6,1,6]])
        b=ann([10,10,4,4],[[10,10,14,10,14,14,10,14]])
        result=compare_scene([a,b],20,20)
        for _,scores,_ in result:
            self.assertEqual(scores['A_box']['rival_exclusive_fraction'],0.)
            self.assertEqual(scores['C_remove_rival_boxes'],scores['A_box'])
            self.assertEqual(scores['D_oracle_mask']['retention'],1.)
            self.assertEqual(scores['D_oracle_mask']['qualifies'],1)

    def test_rival_bbox_removal_can_delete_target(self):
        a=ann([1,1,8,8],[[1,1,9,1,1,9]])
        b=ann([1,1,8,8],[[9,9,9,3,3,9]])
        _,s,_=compare_scene([a,b],12,12)[0]
        self.assertGreater(s['A_box']['rival_exclusive_fraction'],0)
        self.assertEqual(s['C_remove_rival_boxes']['retention'],0)
        self.assertEqual(s['C_remove_rival_boxes']['empty'],1)
        self.assertEqual(s['D_oracle_mask']['rival_exclusive_fraction'],0)

    def test_fragment_union_and_boundary(self):
        a=ann([0,0,8,8],[[0,0,2,0,2,2,0,2],[7,7,8,7,8,8,7,8]])
        _,roi,mask=raster(a,8,8)
        self.assertEqual(roi,(0,0,8,8))
        self.assertTrue(mask[0,0])
        self.assertTrue(mask[7,7])
        self.assertFalse(mask[4,4])

    def test_shared_is_separate_and_empty_fails(self):
        target=np.array([[True,True],[False,False]])
        other=np.array([[True,False],[True,False]])
        s=measure(np.ones_like(target),target,other)
        self.assertEqual(s['retention'],1)
        self.assertEqual(s['rival_exclusive_fraction'],1/3)
        self.assertEqual(s['shared_fraction'],.5)
        self.assertEqual(s['qualifies'],0)
        self.assertEqual(measure(np.zeros_like(target),target,other)['qualifies'],0)

    def test_macro_id_not_pooled_appearance(self):
        a=ann([1,1,8,8],[[1,1,9,1,1,9]])
        b=ann([1,1,8,8],[[9,9,9,3,3,9]])
        one=compare_scene([a],12,12)[0][1]
        two=compare_scene([a,b],12,12)[0][1]
        res=summarize([(1,1,one)]*10+[(1,2,two)])
        expected=(one['C_remove_rival_boxes']['retention']+two['C_remove_rival_boxes']['retention'])/2
        self.assertAlmostEqual(res['methods']['C_remove_rival_boxes']['retention'],expected)
        self.assertEqual(res['individual_ids'],2)
        self.assertEqual(res['appearances'],11)


if __name__=='__main__':
    unittest.main()
