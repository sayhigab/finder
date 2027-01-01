import importlib.util
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None, "Optional SciPy flank measurement")
class FlankOrientationReplayTests(unittest.TestCase):
    def test_frozen_synthetic_controls(self):
        from experiments import acanthurus_flank_orientation_replay as m
        self.assertEqual(m.fixtures(), {"positive_derivatives": 5, "negative_derivatives": 15})

    def test_interpolation_never_passes_padding(self):
        from experiments import acanthurus_flank_orientation_replay as m
        source = np.broadcast_to(np.arange(192, dtype=float), (64, 192))
        for slope in m.SLOPES:
            for alignment in m.SLOPES:
                stressed = m.shift(source, slope, np.arange(192))
                recovered = m.aligned(stressed, alignment)
                self.assertEqual(recovered.shape, (64, 192))
                self.assertTrue(np.isfinite(recovered).all())
                if alignment == -slope:
                    self.assertTrue(np.allclose(recovered[0], recovered[-1]))
        invalid = source.copy()
        invalid[:, 60:90] = np.nan
        with self.assertRaises(ValueError):
            m.aligned(invalid, 0)

    def test_changed_plan_refuses_before_sources(self):
        from experiments import acanthurus_flank_orientation_replay as m
        with tempfile.TemporaryDirectory() as temp:
            plan = Path(temp) / "plan"
            plan.write_text("modified")
            with patch.object(m, "bank_crops", side_effect=AssertionError("must not inspect data")):
                with self.assertRaises(ValueError):
                    m.run(plan, Path(temp), Path(temp))
