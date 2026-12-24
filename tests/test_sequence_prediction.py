import unittest
import numpy as np
from finder_audit.sequence_prediction import pool_event_probabilities,sequence_prediction_metrics


class TestSequencePrediction(unittest.TestCase):
    def test_pool_requires_exact_frame_support(self):
        np.testing.assert_allclose(pool_event_probabilities(["a","b"],{"a":[.6,.4],"b":[.2,.8]},2),[.4,.6])
        for frames,scores in ((["a","a"],{"a":[.6,.4]}),(["a","b"],{"a":[.6,.4]}),
                              (["a"],{"a":[.6,.4],"b":[.6,.4]}),(["a"],{"a":[.6,.6]}),
                              (["a"],{"a":[float("nan"),.4]})):
            with self.assertRaises(ValueError):pool_event_probabilities(frames,scores,2)

    def test_equal_camera_is_not_equal_event(self):
        rows=[("private-a",f"private-{i}",0,[.8,.2]) for i in range(9)]
        rows.append(("private-b","private-last",1,[.9,.1]))
        report=sequence_prediction_metrics(rows,2)
        self.assertEqual(report["event_records"],10)
        self.assertEqual(report["correct_events"],9)
        self.assertAlmostEqual(report["event_accuracy"],.9)
        self.assertAlmostEqual(report["equal_camera_event_accuracy"],.5)
        self.assertIsNone(report["hierarchical_bootstrap_95"])
        self.assertNotIn("private",str(report))

    def test_duplicate_and_empty_and_tie(self):
        row=("g","event",0,[.5,.5])
        with self.assertRaises(ValueError):sequence_prediction_metrics([row,row],2)
        report=sequence_prediction_metrics([row],2)
        self.assertEqual(report["top_score_ties"],1)
        self.assertEqual(report["correct_events"],1)
        self.assertIsNone(sequence_prediction_metrics([],2)["event_accuracy"])
