import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


@unittest.skipUnless(importlib.util.find_spec("scipy") is not None,"Optional SciPy flank measurement")
class TrindadeReplayTest(unittest.TestCase):
    def test_uncertain_not_a_negative_and_no_pixels_opened(self):
        from experiments import acanthurus_trindade_flank_replay as m
        readings = {"readers":[{"id":r, **{t:{"state":m.base.UNKNOWN,"rect":None} for t in ("T","U")}} for r in ("A","B")]}
        confirms = {"readers":[{"id":r,"state":m.base.UNKNOWN} for r in ("A","B")]}
        def fake(path,pin):
            if path.name == "flank-plan.txt":
                return b"plan"
            if path.name == "flank-readings.json":
                return json.dumps(readings).encode()
            if path.name == "flank-confirmations.json":
                return json.dumps(confirms).encode()
            raise AssertionError("must not open pixels with uncertain states")
        with patch.object(m,"read_pin",side_effect=fake):
            result = m.run(Path("."))
        self.assertEqual(result["technical_variants"],0)
        self.assertTrue(all(r["appearance_state"] is None and r["original_method_flags"] is None for r in result["results"]))
        self.assertFalse(result["biological_absence_inferred"])

    def test_altered_plan_aborts_before_reader_or_pixels(self):
        from experiments import acanthurus_trindade_flank_replay as m
        with patch.object(m,"read_pin",side_effect=ValueError("mismatch")) as read:
            with self.assertRaises(ValueError):
                m.run(Path("."))
            self.assertEqual(read.call_count,1)
