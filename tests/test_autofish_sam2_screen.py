import unittest
from pathlib import Path
import tempfile
import json
import hashlib
import numpy as np
try:
    import cv2
except ImportError:
    cv2=None
if cv2 is not None:
    from experiments.autofish_sam2_screen import score_masks,summarize,verify_receipt,run,METHOD


@unittest.skipIf(cv2 is None,"OpenCV optional")
class AutoFishSAM2Tests(unittest.TestCase):
    def test_full_frame_leak_outside_focal_box_is_counted(self):
        a={'bbox':[1,1,3,3],'segmentation':[[1,1,4,1,4,4,1,4]],'fish_id':3}
        b={'bbox':[7,7,3,3],'segmentation':[[7,7,10,7,10,10,7,10]],'fish_id':4}
        pred=np.zeros((2,12,12),bool)
        pred[0,1:5,1:5]=True
        pred[0,7:11,7:11]=True
        pred[1,7:11,7:11]=True
        rows=score_masks([a,b],pred,12,12)
        self.assertEqual(rows[0][1]['retention'],1.)
        self.assertEqual(rows[0][1]['rival_exclusive_fraction'],.5)
        self.assertEqual(rows[0][1]['iou'],.5)
        self.assertEqual(rows[0][1]['qualifies'],0)
        self.assertEqual(rows[1][1]['iou'],1.)

    def test_shape_or_dtype_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            score_masks([],np.zeros((0,2,2),dtype=np.uint8),2,2)
        with self.assertRaises(ValueError):
            score_masks([],np.zeros((1,2,2),dtype=bool),2,2)

    def test_receipt_checks_bytes_and_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            (root/'img').write_bytes(b'ab')
            r=root/'receipt'
            r.write_text(json.dumps([{'file':'img','bytes':2,'sha256':hashlib.sha256(b'ab').hexdigest()}]))
            self.assertEqual(len(verify_receipt(r,root,['img'])),1)
            with self.assertRaises(ValueError):
                verify_receipt(r,root,['other'])
            (root/'img').write_bytes(b'ac')
            with self.assertRaises(ValueError):
                verify_receipt(r,root,['img'])

    def test_macro_by_individual(self):
        a={'bbox':[1,1,3,3],'segmentation':[[1,1,4,1,4,4,1,4]],'fish_id':3}
        full=np.zeros((1,8,8),bool);full[0,1:5,1:5]=True
        pos=score_masks([a],full,8,8)[0][1]
        neg=score_masks([a],np.zeros_like(full),8,8)[0][1]
        agg=summarize([(10,3,pos)]*10+[(10,4,neg)])
        self.assertEqual(agg['methods'][METHOD]['retention'],.5)
        self.assertEqual(agg['methods'][METHOD]['qualifies_appearances'],10)

if __name__=="__main__":
    unittest.main()
