import unittest
import numpy as np
from finder_audit.species_detector import decode_box, flip_box, training_target, GRID


class DetectorGeometryTests(unittest.TestCase):
    def test_flip_and_round_trip(self):
        b=[.15,.21,.45,.82]
        np.testing.assert_allclose(flip_box(flip_box(b)),b)
        c,v=training_target(b)
        np.testing.assert_allclose(decode_box(c,v),b,atol=1e-7)
        c,v=training_target(flip_box(b))
        np.testing.assert_allclose(decode_box(c,v),flip_box(b),atol=1e-7)

    def test_boundary(self):
        for c in (0,GRID*GRID-1):
            b=decode_box(c,[0,1,1,1])
            self.assertTrue(0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1)
        for bad in ([2,0,.1,.1],[0,0,0,.1],[0,0,float("nan"),1]):
            with self.assertRaises(ValueError):
                decode_box(0,bad)
