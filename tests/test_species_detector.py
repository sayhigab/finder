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

    def test_numeric_head_round_trip_and_reject_threshold(self):
        try:
            import torch
        except ImportError:
            self.skipTest("Optional torch not installed")
        from finder_audit.species_detector import Detector, network, SCHEMA, CHANNELS
        from finder_audit.species_engine import BACKBONE_NAME, BACKBONE_SHA256
        torch.manual_seed(42)
        model=network()
        payload={"schema":SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
                 "grid":GRID,"status":"unvalidated_training_only","threshold":None,
                 "mean":[0.]*CHANNELS,"scale":[1.]*CHANNELS,
                 "weights":{k:v.detach().tolist() for k,v in model.state_dict().items()}}
        actual=Detector(payload).propose(np.zeros((CHANNELS,GRID,GRID)))
        self.assertTrue(0<=actual["score"]<=1)
        b=actual["box_xyxy_normalized"]
        self.assertTrue(0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1)
        with self.assertRaises(ValueError):
            Detector(dict(payload,threshold=.9))
        with self.assertRaises(ValueError):
            Detector(dict(payload,scale=[0.]*CHANNELS))
