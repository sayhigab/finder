"""Probability-quality metrics: analytic cases, independent reference, strict CLI."""
import csv
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from finder_audit.calibration import event_probability_quality, summarize_probability_quality, paired_probability_quality
from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata, render_metadata_report
from finder_audit.sequence_scores import audit_sequence_scores
from finder_audit.paired_sequence_scores import audit_paired_sequence_scores


def metrics(labels, probabilities):
    n = len(probabilities[0])
    return summarize_probability_quality(event_probability_quality(y, p, n) for y, p in zip(labels, probabilities))


class CalibrationTests(unittest.TestCase):
    def test_perfect_and_zero_truth(self):
        perfect = metrics([0, 1], [[1, 0], [0, 1]])
        self.assertEqual(perfect["multiclass_brier"], 0)
        self.assertEqual(perfect["mean_negative_log_likelihood"], 0)
        self.assertEqual(perfect["top_label_ece"], 0)
        self.assertEqual(perfect["confidence_bins"][-1]["events"], 2)
        wrong = metrics([0, 1], [[0, 1], [0, 1]])
        self.assertEqual(wrong["multiclass_brier"], 1)
        self.assertEqual(wrong["zero_true_probability_events"], 1)
        self.assertIsNone(wrong["mean_negative_log_likelihood"])
        self.assertEqual(wrong["top_label_ece"], .5)
        self.assertEqual(wrong["confidence_minus_accuracy"], .5)
        self.assertNotIn("Infinity", json.dumps(wrong, allow_nan=False))

    def test_binary_tie_and_fixed_bin_edges(self):
        tied = metrics([0, 1, 1], [[.5,.5], [.5,.5], [.2,.8]])
        self.assertEqual(tied["confidence_bins"][5]["events"], 2)
        self.assertEqual(tied["confidence_bins"][8]["events"], 1)
        self.assertEqual(tied["confidence_bins"][0]["events"], 0)
        self.assertIsNone(tied["confidence_bins"][0]["mean_confidence"])
        self.assertAlmostEqual(tied["accuracy"], 2/3)
        self.assertAlmostEqual(tied["top_label_ece"], .2/3)
        self.assertAlmostEqual(tied["mean_negative_log_likelihood"], -(2*math.log(.5)+math.log(.8))/3)
        self.assertAlmostEqual(tied["multiclass_brier"], (1+.08)/3)
        # Never average per-frame loss; opposing probabilities pooled to a tie.
        self.assertEqual(event_probability_quality(0,[.5,.5],2)[1],1)

    def test_reference_multiclass_and_scale(self):
        rng = np.random.default_rng(712)
        p = rng.dirichlet(np.ones(5),size=103)
        y = rng.integers(0,5,size=103)
        actual = metrics(y.tolist(), p)
        truth = np.eye(5)[y]
        confidence=p.max(axis=1)
        correct=(p.argmax(axis=1)==y)
        self.assertAlmostEqual(actual["multiclass_brier"],np.square(p-truth).sum(axis=1).mean())
        self.assertAlmostEqual(actual["mean_negative_log_likelihood"],-np.log(p[np.arange(len(y)),y]).mean())
        ece=0.
        for lo,hi in zip(np.linspace(0,1,11)[:-1],np.linspace(0,1,11)[1:]):
            mask=(confidence>=lo)&((confidence<hi) if hi<1 else (confidence<=hi))
            if mask.any(): ece+=mask.mean()*abs(confidence[mask].mean()-correct[mask].mean())
        self.assertAlmostEqual(actual["top_label_ece"],ece)
        try:
            from sklearn.metrics import log_loss
        except ImportError:
            pass
        else:
            self.assertAlmostEqual(actual["mean_negative_log_likelihood"],log_loss(y,p,labels=list(range(5))))
        # All configured classes, including classes absent from truth, count in Brier.
        self.assertAlmostEqual(metrics([0],[[.5,.25,.25]])["multiclass_brier"],.375)
        # Accepted tiny sum deviation is normalized only for probability diagnostics.
        result=metrics([0],[[.6,.4000001]])
        self.assertAlmostEqual(result["mean_confidence"],.6/1.0000001)
        self.assertAlmostEqual(result["multiclass_brier"],2*(1-.6/1.0000001)**2)
        tiny=metrics([0],[[5e-324,1.]])
        self.assertTrue(math.isfinite(tiny["mean_negative_log_likelihood"]))
        self.assertEqual(tiny["zero_true_probability_events"],0)

    def test_empty_rejected_invalid_and_bounded(self):
        self.assertIsNone(summarize_probability_quality([]))
        self.assertIsNone(paired_probability_quality([],[]))
        with self.assertRaises(ValueError): paired_probability_quality([(1.,1,0.,0.)],[])
        for y,p,n in ((2,[.5,.5],2),(True,[.5,.5],2),(0,[float("nan"),1],2),(0,[.1,.1],2),(0,[-.1,1.1],2)):
            with self.assertRaises(ValueError):event_probability_quality(y,p,n)
        with patch("finder_audit.calibration.MAX_EVENTS",1):
            with self.assertRaisesRegex(ValueError,"budget"):
                summarize_probability_quality([(1.,1,0.,0.)]*2)


class CalibrationIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)
        self.m,self.f,self.a,self.b,self.c=[self.path/n for n in ("events.csv","frames.csv","a.csv","b.csv","classes.json")]
        self.files={
            self.m: (["event_id","group","split","label"], [
                ("private-event1","private-group1","train","private-a"),
                ("private-event2","private-group1","test","private-a"),
                ("private-event3","private-group2","test","private-b")]),
            self.f: (["frame_id","event_id"],[
                ("private-frame1","private-event1"),("private-frame2","private-event2"),
                ("private-frame3","private-event2"),("private-frame4","private-event3")]),
            self.a: (["frame_id","probabilities"],[
                ("private-frame1","[1,0]"),("private-frame2","[1,0]"),("private-frame3","[0,1]"),("private-frame4","[1,0]")]),
            self.b: (["frame_id","probabilities"],[
                ("private-frame1","[1,0]"),("private-frame2","[0.8,0.2]"),("private-frame3","[0.8,0.2]"),("private-frame4","[0.2,0.8]")]),
        }
        self.write()
        self.c.write_text('{"schema_version":1,"labels":["private-a","private-b"]}',encoding="utf-8")
    def tearDown(self):self.tmp.cleanup()
    def write(self,reverse=False):
        for f,(header,rows) in self.files.items():
            with f.open("w",newline="",encoding="utf-8") as handle:
                w=csv.writer(handle);w.writerow(header);w.writerows(reversed(rows) if reverse else rows)
    def single(self,**kw):return audit_sequence_scores(self.m,self.f,self.a,self.c,**kw)
    def paired(self,**kw):return audit_paired_sequence_scores(self.m,self.f,self.a,self.b,self.c,**kw)

    def test_same_complete_pooled_events_and_default_identity(self):
        default=self.paired(class_support=True)
        result=self.paired(class_support=True,calibration=True)
        single=self.single(calibration=True)
        s=result["metrics_by_scope"]
        self.assertEqual(s["test"]["calibration"]["first"]["events"],2)
        self.assertAlmostEqual(s["test"]["calibration"]["first"]["multiclass_brier"],1.25)
        self.assertAlmostEqual(s["test"]["calibration"]["second"]["multiclass_brier"],.08)
        self.assertAlmostEqual(s["test"]["calibration"]["second_minus_first"]["multiclass_brier"],-1.17)
        self.assertIsNone(s["test"]["calibration"]["second_minus_first"]["mean_negative_log_likelihood"])
        self.assertEqual(s["test_known_groups"]["calibration"]["first"]["zero_true_probability_events"],0)
        self.assertEqual(s["test_new_groups"]["calibration"]["first"]["zero_true_probability_events"],1)
        self.assertEqual(s["test_known_groups"]["calibration"]["first"]["accuracy"],1)
        self.assertIsNone(single["metrics_by_scope"]["validation"]["calibration"])
        for scope in s:
            self.assertEqual(s[scope]["calibration"]["first"],single["metrics_by_scope"][scope]["calibration"])
        before=json.loads(json.dumps(result["metrics_by_scope"]))
        self.write(reverse=True)
        self.assertEqual(self.paired(class_support=True,calibration=True)["metrics_by_scope"],before)
        for scope in s.values():scope.pop("calibration")
        self.assertEqual(default,result)
        for scope in single["metrics_by_scope"].values():scope.pop("calibration")
        orig=self.single()
        self.assertEqual(single["metrics_by_scope"],orig["metrics_by_scope"])
        self.files[self.a][1].pop()
        self.write()
        with self.assertRaisesRegex(ValueError,"Missing declared frame"):self.paired(calibration=True)

    def test_cli_bilingual_offline_privacy_and_empty_scope(self):
        self.files[self.m][1][-1]=("private-event3","private-group1","test","private-b")
        self.write()
        common=["--metadata",str(self.m),"--frames",str(self.f),"--class-order",str(self.c)]
        for paired in (False,True):
            out=self.path/("paired" if paired else "solo")
            cmd="paired-sequence-scores" if paired else "sequence-scores"
            inputs=["--first",str(self.a),"--second",str(self.b),"--class-support"] if paired else ["--scores",str(self.a)]
            main([cmd,*common,*inputs,"--calibration","--output",str(out),"--report-locale","pt-BR"])
            record,report=load_completed_metadata(out)
            self.assertTrue(record["config"]["calibration"])
            self.assertIsNone(report["metrics_by_scope"]["test_new_groups"]["calibration"])
            self.assertIn("Qualidade das probabilidades",(out/"report.html").read_text())
            self.assertNotIn("private-",json.dumps(report))
            for name in ("report.html","run.json"):
                self.assertNotIn("private-",(out/name).read_text())
            en=render_metadata_report(report,cmd,"en")
            self.assertIn("Event probability quality",en)
            self.assertIn("Events with zero true-class probability",en)
            self.assertNotIn("private-",en)
            report["metrics_by_scope"]["test"]["calibration"]=None
            with self.assertRaisesRegex(ValueError,"Nonempty scope"):render_metadata_report(report,cmd)
        for f in (*self.files,self.c):f.unlink()
        for directory in ("solo","paired"):
            out=self.path/directory
            main(["render-metadata-report","--run",str(out),"--output",str(self.path/(directory+"-en"))])
            self.assertIn("Event probability quality",(self.path/(directory+"-en")/"report.html").read_text())
