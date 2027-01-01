import importlib.util
import unittest
import numpy as np


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None, "Optional SciPy mask experiment")
class CoralscapesBoxMaskDevTests(unittest.TestCase):
    def test_size_selection_and_exclude_tiny(self):
        from experiments.coralscapes_box_mask_dev import choose_instances,box_of,box_fill
        labels=np.zeros((30,60),np.uint16)
        labels[:10,:20]=50001
        labels[10:18,:8]=50002
        labels[18:20,:4]=50003
        self.assertEqual(choose_instances(labels,labels),[("large",50001,200),("small",50002,64)])
        self.assertEqual(box_of(labels==50002),[0,10,8,18])
        self.assertEqual(int(box_fill((60,30),[0,10,8,18]).sum()),64)
        self.assertEqual(choose_instances(labels,np.zeros_like(labels)),[])

    def test_canonical_site_extremes(self):
        from experiments.coralscapes_box_mask_dev import canonical_rows
        rows=[{"idx":i,"stem":str(i),"site":str(i//100)} for i in range(473)]
        self.assertEqual([r["idx"] for r in canonical_rows(rows)],[0,99,100,199,200,299,300,399,400,472])
        with self.assertRaises(ValueError):
            canonical_rows(rows[:-1])
