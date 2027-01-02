import unittest
from pathlib import Path
import tempfile
import numpy as np
try:
    import cv2
except ImportError:
    cv2=None
if cv2 is not None:
    from experiments.autofish_pixel_segmentation import selection,grab,scores,compare,aggregate,run


@unittest.skipIf(cv2 is None,"OpenCV optional")
class AutoFishPixelTests(unittest.TestCase):
    def test_selection_frozen(self):
        self.assertEqual(selection(),[
            'group_10/00038.png','group_10/00050.png','group_14/00023.png',
            'group_14/00054.png','group_20/00010.png','group_20/00055.png',
            'group_21/00027.png','group_21/00047.png'])

    def test_modified_receipt_blocks_before_pixels(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            ann=root/'annotations'; plan=root/'plan'; receipt=root/'receipt'
            for p in (ann,plan,receipt):
                p.write_text('tampered')
            with patch('experiments.autofish_pixel_segmentation.cv2.imread') as read:
                with self.assertRaisesRegex(ValueError,'receipt changed'):
                    run(ann,plan,receipt,root)
                read.assert_not_called()

    def test_center_overlap_abstains(self):
        im=np.zeros((64,64,3),np.uint8)
        counts=np.zeros((64,64),np.uint8)
        counts[8:56,8:56]=2
        _,mask,reason=grab(im,(8,8,56,56),counts,True)
        self.assertEqual(reason,"no_exclusive_center")
        self.assertFalse(mask.any())

    def test_background_and_iou(self):
        inc=np.ones((2,2),bool)
        target=np.array([[True,False],[False,False]])
        rival=np.array([[False,True],[False,False]])
        s=scores(inc,target,rival)
        self.assertEqual(s['background_fraction'],.5)
        self.assertEqual(s['iou'],.25)
        self.assertEqual(s['rival_exclusive_fraction'],.5)

    def test_actual_pixel_mask_and_deterministic(self):
        im=np.full((96,96,3),20,np.uint8)
        cv2.ellipse(im,(48,48),(25,11),0,0,360,(200,100,150),-1)
        box=(20,34,77,63)
        counts=np.zeros(im.shape[:2],np.uint8)
        counts[34:63,20:77]=1
        for seeded in (False,True):
            a=grab(im,box,counts,seeded)
            b=grab(im,box,counts,seeded)
            self.assertEqual(a[0],b[0])
            self.assertTrue(np.array_equal(a[1],b[1]))
            self.assertGreater(a[1].sum(),500)
            self.assertLess(a[1].sum(),57*29)
            self.assertIsNone(a[2])

    def test_reference_does_not_drive_prediction(self):
        from unittest.mock import patch
        im=np.zeros((64,64,3),np.uint8)
        im[13:41,15:45]=(200,80,100)
        a={'bbox':[12,10,40,40],'segmentation':[[15,13,44,13,44,40,15,40]],'fish_id':1}
        import experiments.autofish_pixel_segmentation as mod
        calls=[]
        real_grab=mod.grab
        real_raster=mod.raster
        def g(*args):
            calls.append('grab')
            return real_grab(*args)
        def r(*args):
            calls.append('raster')
            return real_raster(*args)
        with patch.object(mod,'grab',g),patch.object(mod,'raster',r):
            row=compare(im,[a])
        self.assertEqual(calls,['grab','grab','raster'])
        self.assertEqual(row[0][1]['D_oracle']['iou'],1.)
        self.assertEqual(aggregate([(10,*row[0])])['individuals'],1)

if __name__=="__main__":
    unittest.main()
