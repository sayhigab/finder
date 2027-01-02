"""Synthetic checks for the fixed development-only presence probe."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_probe as p

class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.x=np.array([[0],[1],[0],[1]],float)
        self.y=[0,1,0,1]
        self.rows=[{"label":i%2,"group":[i//2,"prefix",1,True,"x"]} for i in range(4)]
    def test_fit(self):
        w,b,f=p.logistic(self.x,self.y)
        self.assertGreater(w[0],0)
        self.assertGreaterEqual(f["initial_objective"],f["final_objective"])
    def test_calibration(self):
        t,ba=p.threshold(self.x[:,0],self.rows)
        self.assertEqual(ba,1)
        self.assertGreater(t,0);self.assertLessEqual(t,1)
    def test_metrics(self):
        self.assertEqual(p.metrics(self.y,self.x[:,0]>.5)["balanced_accuracy"],1)
    def test_paired_order(self):
        self.assertEqual(p.paired_order(self.rows,self.x[:,0]),{"fish_higher":2})
    def test_metadata_cannot_distinguish_pair(self):
        m,n=p.one_hot(self.rows,[self.rows])
        np.testing.assert_array_equal(m,n)
        np.testing.assert_array_equal(m[0],m[1])
