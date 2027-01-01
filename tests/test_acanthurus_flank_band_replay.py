import importlib.util
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None,"Optional SciPy flank measurement")
class FlankBandReplayTests(unittest.TestCase):
    def test_controls_and_vertical_pattern(self):
        from experiments.acanthurus_flank_band_replay import measure
        x=np.arange(192)
        fixtures=[
            (np.full((64,192),128.),False),
            (np.tile(50+.7*x,(64,1)),False),
            (np.tile(145-30*(np.cos(x*2*np.pi/24)>.7),(64,1)),True),
            (np.tile((145-30*(np.cos(np.arange(64)*2*np.pi/8)>.7))[:,None],(1,192)),False),
            (np.tile(145-50*np.exp(-((x-96)/6)**2),(64,1)),False),
        ]
        for arr,want in fixtures:
            with self.subTest(want=want):
                self.assertEqual(set(measure(Image.fromarray(np.uint8(arr))).values()),{want})

    def test_geometry_gate_and_missing_confirmations(self):
        from experiments import acanthurus_flank_band_replay as m
        self.assertIsNone(m.overlap([0,0,100,40],[75,0,175,40]))
        self.assertEqual(m.overlap([0,0,100,50],[10,0,110,50]),(10,0,100,50))
        row={"state":m.PRESENT,"rect":[0,0,100,50]}
        v={"F01":(Image.new("RGB",(100,50)),None,"controlled")}
        reads=[{"F01":row},{"F01":row}]
        with patch.object(m,"measure",side_effect=AssertionError("Must abstain")):
            with self.assertRaises(ValueError):
                m.evaluate(v,reads,[{},{}])
            out=m.evaluate(v,reads,[{"F01":m.PRESENT},{"F01":m.UNKNOWN}])
        self.assertEqual(out["modalities"]["controlled"]["evaluated"],0)
        self.assertIsNone(out["identified_taxon"])

    def test_uncertainty_never_counted_as_negative(self):
        from experiments import acanthurus_flank_band_replay as m
        v={"F01":(Image.new("RGB",(100,50)),None,"field")}
        row={"state":m.UNKNOWN,"rect":None}
        with patch.object(m,"measure",side_effect=AssertionError("Must abstain")):
            out=m.evaluate(v,[{"F01":row},{"F01":row}],[{},{}])
        self.assertEqual(out["modalities"]["field"]["uncertain"],1)
        self.assertEqual(out["modalities"]["field"]["not_visible"],0)
