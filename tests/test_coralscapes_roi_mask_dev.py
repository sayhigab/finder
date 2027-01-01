import importlib.util
import unittest
import numpy as np


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None,"Optional ROI comparison")
class CoralscapesROITest(unittest.TestCase):
    def test_crop_projection(self):
        from experiments.coralscapes_roi_mask_dev import roi_box,project_mask
        roi,local=roi_box([10,10,20,20],(100,100))
        self.assertEqual((roi,local),([0,0,30,30],[10,10,20,20]))
        mask=np.zeros((30,30),bool);mask[10:20,10:20]=True
        full=project_mask(mask,roi,(100,100),(100,100))
        self.assertEqual(int(full.sum()),100)
        self.assertTrue(full[15,15])
        self.assertFalse(full[5,5])
        self.assertIsNone(project_mask(None,roi,(100,100),(100,100)))

    def test_fresh_rows_exclude_prior_clips(self):
        from experiments.coralscapes_roi_mask_dev import fresh_rows
        from experiments.coralscapes_box_mask_dev import canonical_rows
        rows=[{"idx":i,"stem":f"clip{i}_000","site":str(i//100)} for i in range(473)]
        old=canonical_rows(rows);new=fresh_rows(rows,old)
        self.assertEqual(len(new),5)
        self.assertEqual(set(r["idx"] for r in old)&set(r["idx"] for r in new),set())
