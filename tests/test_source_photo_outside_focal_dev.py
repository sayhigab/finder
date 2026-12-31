"""Synthetic geometry and common-roster checks for an outside-box control."""
import unittest
from unittest.mock import patch
import numpy as np
from experiments import source_photo_outside_focal_dev as o


class OutsideFocal(unittest.TestCase):
    def test_largest_strip_and_fixed_tie(self):
        self.assertEqual(o.outside_box((1000,1000),(300,300,700,700)),(0,0,1000,250))
        self.assertEqual(o.outside_box((1000,500),(0,0,700,1000)),(750,0,1000,500))
        self.assertEqual(o.outside_box((1001,501),(0,0,701,1000)),(752,0,1001,501))

    def test_no_valid_background_and_geometry_validation(self):
        self.assertIsNone(o.outside_box((1000,500),(50,50,950,950)))
        self.assertIsNone(o.outside_box((150,80),(400,400,600,600)))
        for box in ((0,0,0,1000),(0,0,1001,1000),(True,0,1000,1000)):
            with self.assertRaises(ValueError):
                o.outside_box((1000,500),box)

    def test_pair_support_and_outside_to_whole_distinct(self):
        rows=[{"sha256":str(i)*64,"taxon":{"name":label}}
              for i,label in enumerate(("B","B","C"))]
        a,b=np.array([1.,0.]),np.array([0.,1.])
        features=[{"whole":a,"crop":a,"outside":b},
                  {"whole":a,"crop":a,"outside":b},
                  {"whole":b,"crop":b,"outside":a}]
        with patch.object(o.s,"comparison_support",return_value=([(0,[1,2])],0,0)) as support:
            out=o.nominal(rows,features,rows)
        support.assert_called_once_with(rows,rows)
        self.assertEqual(out["paired_comparisons"]["whole_to_whole"]["nominal_hits"],1)
        self.assertEqual(out["paired_comparisons"]["outside_to_outside"]["nominal_hits"],1)
        self.assertEqual(out["paired_comparisons"]["outside_to_whole"]["nominal_hits"],0)


if __name__=="__main__":
    unittest.main()
