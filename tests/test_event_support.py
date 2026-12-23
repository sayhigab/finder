import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image

from finder_audit.core import Sample, audit
from finder_audit.event_support import event_summary, event_diagnostics, _hierarchical_interval


class EventSupportTests(unittest.TestCase):
    def test_burst_frames_do_not_dominate_event_accuracy(self):
        rows=[("camera-a","long","a",1)]*99+[("camera-a","short","a",0)]
        result=event_summary(rows)
        self.assertEqual(result["n_images"],100)
        self.assertEqual(result["n_events"],2)
        self.assertEqual(result["max_images_per_event"],99)
        self.assertEqual(result["multi_image_events"],1)
        self.assertEqual(result["equal_event_mean"],.5)
        self.assertEqual(result["equal_camera_event_mean"],.5)
        self.assertIsNone(result["hierarchical_bootstrap_95"])

    def test_camera_scoped_event_identity_and_balanced_means(self):
        rows=[("a","same","a",1),("a","same","b",0),("a","another","a",1),
              ("b","same","a",0)]
        result=event_summary(rows)
        self.assertEqual(result["n_events"],3)
        self.assertEqual(result["mixed_label_events"],1)
        self.assertEqual(result["single_event_groups"],1)
        self.assertEqual(result["equal_event_mean"],.5)
        self.assertEqual(result["equal_camera_event_mean"],.375)

    def test_hierarchical_interval_resamples_and_is_deterministic(self):
        events=[np.array([0.,1.]) for _ in range(5)]
        interval, reason=_hierarchical_interval(events,42)
        self.assertIsNone(reason)
        self.assertEqual((interval,reason),_hierarchical_interval(events,42))
        self.assertLess(interval[0],.5)
        self.assertGreater(interval[1],.5)
        constant=[np.array([.25]) for _ in range(5)]
        self.assertEqual(_hierarchical_interval(constant,42),([.25,.25],None))

    def test_draw_budget_reports_reason_instead_of_partial_interval(self):
        with patch("finder_audit.event_support.MAX_EVENT_DRAWS", 5):
            r=event_summary([(str(i),"event","a",1) for i in range(5)])
        self.assertEqual(r["equal_camera_event_mean"],1)
        self.assertIsNone(r["hierarchical_bootstrap_95"])
        self.assertEqual(r["interval_unavailable_reason"],"draw_budget")

    def test_missing_controls_and_signed_contrast(self):
        def make(control):
            preds={"original":{"label":"a"},"foreground_masked":{"label":"b"}}
            if control:
                preds["random_background_masked"]={"label":"a"}
            return {"group":"cam","label":"a","predictions":preds}
        r=event_diagnostics([(make(True),"x"),(make(False),"x"),(make(False),"y")])
        self.assertEqual(r["original_accuracy"]["n_events"],2)
        self.assertEqual(r["matched_control_contrast"]["n_events"],1)
        self.assertEqual(r["matched_control_contrast"]["equal_event_mean"],1)
        missing=event_diagnostics([(make(False),"x")])
        self.assertIsNone(missing["matched_control_contrast"]["equal_event_mean"])
        self.assertEqual(missing["matched_control_contrast"]["interval_unavailable_reason"],"no_support")

    def test_core_does_not_add_raw_event_ids_to_public_rows(self):
        with tempfile.TemporaryDirectory() as d:
            file=Path(d)/"a.png"
            Image.new("RGB",(10,10),"red").save(file)
            s=[Sample(file,"a","test","cam",seq,(0,0,2,2))
               for seq in ("PRIVATE_EVENT_X","PRIVATE_EVENT_X","PRIVATE_EVENT_Y")]
            result=audit(s,lambda im:("a",1.))
        self.assertNotIn("PRIVATE_EVENT",json.dumps(result))
        self.assertEqual(result["event_support"]["all_test"]["original_accuracy"]["n_events"],2)
