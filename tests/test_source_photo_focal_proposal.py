"""Synthetic-only regression tests for proposal geometry and private input gates."""
import copy
import unittest
from unittest.mock import patch

from experiments import source_photo_focal_proposal as a
import test_source_photo_color_profile_audit as fixtures


class GeometryTest(unittest.TestCase):
    def test_pixel_clipping_landscape_and_portrait(self):
        self.assertEqual(a.normalize_box((100, 50, 500, 350), 500, 250),
                         (200., 200., 1000., 1000.))
        self.assertEqual(a.normalize_box((50, 100, 350, 500), 250, 500),
                         (200., 200., 1000., 1000.))
        self.assertIsNone(a.normalize_box((10, 350, 70, 400), 500, 250))
        with self.assertRaises(a.h.NasoFieldError):
            a.normalize_box((0, float("nan"), 1, 2), 500, 250)

    def test_iou_and_coverage_distinguish_full_frame(self):
        ref = (250, 250, 750, 750)
        self.assertEqual(a.box_metrics(a.WHOLE, ref), (.25, 1., 1.))
        self.assertEqual(a.box_metrics(ref, ref), (1., 1., .25))
        self.assertEqual(a.box_metrics(None, ref), (0., 0., 0.))
        self.assertAlmostEqual(a.box_metrics(a.CENTER, ref)[0], .25/.64)


class GateTest(unittest.TestCase):
    setUp = fixtures.CLIColorProfileTest.setUp
    put = fixtures.CLIColorProfileTest.put
    jsonfile = fixtures.CLIColorProfileTest.jsonfile
    row = fixtures.CLIColorProfileTest.row
    box = fixtures.CLIColorProfileTest.box
    setup_case = fixtures.CLIColorProfileTest.setup_case
    hold_entry = fixtures.CLIColorProfileTest.hold_entry
    flags = fixtures.CLIColorProfileTest.flags

    def run_case(self, flags):
        options = dict(zip(flags[::2], flags[1::2]))
        return a.run(self.root,options["--registry"],options["--registry-sha256"],
                     options["--boxes"],options["--boxes-sha256"],
                     options["--holds"],options["--holds-sha256"],a.r.USAGE,None,4)

    def test_held_digital_alias_not_opened(self):
        held = self.row(1)
        alias = copy.deepcopy(held)
        alias.update(record_id="private2", file="photo2.png")
        self.put(alias["file"], (self.root/held["file"]).read_bytes())
        active = self.row(3)
        flags = self.flags([held,alias,active], [active], [alias])
        (self.root/held["file"]).unlink()
        (self.root/alias["file"]).unlink()
        with patch.object(a,"load_detector", return_value=(lambda im: a.WHOLE,{"mock":True})) as load:
            result = self.run_case(flags)
        load.assert_called_once()
        self.assertEqual(result["held_digital_records_excluded"],2)
        self.assertEqual(result["methods"]["owlv2_top_proposal"],result["methods"]["whole"])
        self.assertEqual(result["methods"]["whole"]["images"],1)
        for key in ("species_prediction","automatic_acceptance","model_eligible","scientific_validation"):
            self.assertFalse(result[key])

    def test_pin_mismatch_stops_before_loading_model(self):
        active = self.row(1)
        flags = self.flags([active],[active],[])
        flags[flags.index("--holds-sha256")+1] = "a"*64
        with patch.object(a,"load_detector") as load, self.assertRaises(a.h.NasoFieldError):
            self.run_case(flags)
        load.assert_not_called()
