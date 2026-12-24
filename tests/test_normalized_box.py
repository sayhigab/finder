"""Exact geometry boundaries and consistency with pixel import."""
from fractions import Fraction
import unittest

from finder_audit.normalized_box import BOX, normalized_box, pixel_box


def row(*values):
    return dict(zip(BOX,values))


class NormalizedBoxTests(unittest.TestCase):
    def test_all_mutually_exclusive_states(self):
        examples=(
            (("","","",""),"missing"),
            (("0","","1","1"),"partial"),
            (("nan","0","1","1"),"invalid_numeric"),
            (("Infinity","0","1","1"),"invalid_numeric"),
            (("0_0","0","1","1"),"invalid_numeric"),
            (("0","0","1e999999999999999999999999","1"),"invalid_numeric"),
            (("0","0","1e-129","1"),"unsupported_precision"),
            (("0","0","0."+"1"*65,"1"),"unsupported_precision"),
            (("0"*257,"0","1","1"),"unsupported_precision"),
            (("0","0","0","1"),"nonpositive_extent"),
            (("0","0","-.1","1"),"nonpositive_extent"),
            (("-.000000000000000000001","0","1","1"),"out_of_bounds"),
            (("0.9000000001","0","0.1","1"),"out_of_bounds"),
            (("0.9","0","0.10000000000000000000000000001","1"),"out_of_bounds"),
            (("0","0.9","1","0.10000000000000000000000000001"),"out_of_bounds"),
            ((".9","+0","1e-1","1.0"),"valid"),
            (("0","0","1e-128","1e-128"),"valid"),
        )
        for values,state in examples:
            with self.subTest(state=state,values=values):
                data=row(*values)
                actual,coords=normalized_box(data)
                self.assertEqual(actual,state)
                if state=="valid":
                    self.assertTrue(all(isinstance(v,Fraction) for v in coords))
                    result=pixel_box(data,101,53)
                    self.assertTrue(0<=result[0]<result[2]<=101)
                    self.assertTrue(0<=result[1]<result[3]<=53)
                else:
                    self.assertIsNone(coords)
                    with self.assertRaisesRegex(ValueError,state):
                        pixel_box(data,101,53)

    def test_exact_shared_pixel_edges(self):
        self.assertEqual(pixel_box(row("0.1","0.1","0.2","0.2"),100,50),(10,5,30,15))
        self.assertEqual(pixel_box(row("0.9","0.9","0.1","0.1"),101,53),(90,47,101,53))
        self.assertEqual(pixel_box(row("0","0","1e-128","1e-128"),100,50),(0,0,1,1))
        self.assertEqual(pixel_box(row("0.1","0.1","0.2","0.2"),101,53),(10,5,31,16))
