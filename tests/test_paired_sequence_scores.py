import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata
from finder_audit.paired_sequence_scores import audit_paired_sequence_scores
from finder_audit.sequence_scores import EVENT_FIELDS,FRAME_FIELDS,SCORE_FIELDS,audit_sequence_scores


def write(path,fields,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)


class PairedSequenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.m,self.f,self.a,self.b,self.c=[self.root/n for n in ("m.csv","f.csv","a.csv","b.csv","c.json")]
        self.events=[("secret-e1","secret-g1","train","secret-a"),("secret-e2","secret-g1","test","secret-a"),
                     ("secret-e3","secret-g2","test","secret-b"),("secret-e4","secret-g2","validation","secret-b")]
        self.frames=[("secret-f1","secret-e1"),("secret-f2","secret-e2"),("secret-f3","secret-e2"),
                     ("secret-f4","secret-e3"),("secret-f5","secret-e4")]
        self.first=[("secret-f1","[0.9,0.1]"),("secret-f2","[0.9,0.1]"),("secret-f3","[0.1,0.9]"),
                    ("secret-f4","[0.7,0.3]"),("secret-f5","[0.1,0.9]")]
        self.second=[("secret-f1","[0.9,0.1]"),("secret-f2","[0.3,0.7]"),("secret-f3","[0.3,0.7]"),
                     ("secret-f4","[0.1,0.9]"),("secret-f5","[0.1,0.9]")]
        self.write()
    def tearDown(self):self.tmp.cleanup()
    def write(self):
        for p,h,r in ((self.m,EVENT_FIELDS,self.events),(self.f,FRAME_FIELDS,self.frames),(self.a,SCORE_FIELDS,self.first),(self.b,SCORE_FIELDS,self.second)):
            write(p,h,r)
        self.c.write_text(json.dumps({"schema_version":1,"labels":["secret-a","secret-b"]}))
    def audit(self):return audit_paired_sequence_scores(self.m,self.f,self.a,self.b,self.c)
    def test_known_new_and_ties(self):
        r=self.audit();s=r["metrics_by_scope"]
        self.assertEqual(s["test"]["paired_test"]["first_correct"],1)
        self.assertEqual(s["test"]["paired_test"]["second_correct"],1)
        self.assertEqual(s["test"]["first_top_ties"],1)
        self.assertEqual(s["test"]["prediction_disagreements"],2)
        self.assertEqual(s["test_known_groups"]["paired_test"]["first_only_correct"],1)
        self.assertEqual(s["test_new_groups"]["paired_test"]["second_only_correct"],1)
        for name,p in (("first",self.a),("second",self.b)):
            single=audit_sequence_scores(self.m,self.f,p,self.c)["metrics_by_scope"]
            for scope,v in s.items():
                self.assertEqual(v["paired_test"][name+"_correct"],single[scope]["correct_events"])
                self.assertEqual(v["paired_test"][name+"_macro_stratum_accuracy"],single[scope]["equal_camera_event_accuracy"])
        self.events.reverse();self.first.reverse();self.second.reverse();self.frames.reverse();self.write()
        self.assertEqual(self.audit()["metrics_by_scope"],s)
    def test_opt_in_class_support_uses_pooled_events_and_scope_truth(self):
        original=self.audit()
        r=audit_paired_sequence_scores(self.m,self.f,self.a,self.b,self.c,class_support=True)
        overall=r["metrics_by_scope"]["test"]["class_support"]
        self.assertEqual(overall["events"],2)
        self.assertEqual(overall["first_balanced_accuracy"],0.5)
        self.assertEqual(overall["second_balanced_accuracy"],0.5)
        self.assertTrue(overall["first_single_prediction_on_multiclass_truth"])
        self.assertTrue(overall["second_single_prediction_on_multiclass_truth"])
        self.assertEqual(overall["class_results"][0]["first_predicted"],2)
        self.assertEqual(overall["class_results"][1]["second_predicted"],2)
        known=r["metrics_by_scope"]["test_known_groups"]["class_support"]
        new=r["metrics_by_scope"]["test_new_groups"]["class_support"]
        self.assertEqual((known["first_balanced_accuracy"],known["second_balanced_accuracy"]),(1,0))
        self.assertEqual((new["first_balanced_accuracy"],new["second_balanced_accuracy"]),(0,1))
        self.assertEqual(known["second_outside_truth_events"],1)
        self.assertEqual(new["first_outside_truth_events"],1)
        self.assertFalse(known["first_single_prediction_on_multiclass_truth"])
        for scope in r["metrics_by_scope"].values():
            scope.pop("class_support")
        self.assertEqual(r,original)
    def test_opt_in_empty_scope_and_cli_privacy(self):
        self.events[2]=("secret-e3","secret-g1","test","secret-b");self.write()
        out=self.root/"class-out"
        main(["paired-sequence-scores","--metadata",str(self.m),"--frames",str(self.f),"--first",str(self.a),"--second",str(self.b),"--class-order",str(self.c),"--output",str(out),"--report-locale","pt-BR","--class-support"])
        record,r=load_completed_metadata(out)
        self.assertTrue(record["config"]["class_support"])
        self.assertIsNone(r["metrics_by_scope"]["test_new_groups"]["class_support"])
        self.assertIn("Suporte por classe e acurácia balanceada",(out/"report.html").read_text())
        self.assertIn("Nenhum evento de teste declarado neste escopo.",(out/"report.html").read_text())
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"class-en")])
        self.assertIn("Class ordinals are local to each scope",(self.root/"class-en"/"report.html").read_text())
        for p in (out/"paired_sequence_scores.json",out/"report.html",out/"run.json",self.root/"class-en"/"report.html"):
            self.assertNotIn("secret-",p.read_text())
    def test_reject_incomplete_and_invalid_both_sides(self):
        for f,rows in ((self.a,self.first),(self.b,self.second)):
            for invalid in (rows[1:],rows+[rows[0]],rows+[("extra","[0.2,0.8]")],[(rows[0][0],"[1,1]")]+rows[1:]):
                write(f,SCORE_FIELDS,invalid)
                with self.assertRaises(ValueError):self.audit()
                with self.assertRaises(ValueError):
                    audit_paired_sequence_scores(self.m,self.f,self.a,self.b,self.c,class_support=True)
                write(f,SCORE_FIELDS,rows)
        with patch("finder_audit.paired_sequence_scores.MAX_TEST_GROUPS",1):
            with self.assertRaisesRegex(ValueError,"1,000"):self.audit()
    def test_empty_scope_and_report_privacy(self):
        self.events[2]=("secret-e3","secret-g1","test","secret-b");self.write()
        self.assertIsNone(self.audit()["metrics_by_scope"]["test_new_groups"]["paired_test"])
        out=self.root/"out"
        main(["paired-sequence-scores","--metadata",str(self.m),"--frames",str(self.f),"--first",str(self.a),"--second",str(self.b),"--class-order",str(self.c),"--output",str(out),"--report-locale","pt-BR"])
        record,r=load_completed_metadata(out)
        self.assertNotIn("class_support",record["config"])
        self.assertEqual(record["metadata_source_sha256"],r["source_sha256"])
        self.assertIn("Previsões pareadas por sequência",(out/"report.html").read_text())
        for p in (self.m,self.f,self.a,self.b,self.c):p.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Paired whole-event predictions",(self.root/"en"/"report.html").read_text())
        for p in (out/"paired_sequence_scores.json",out/"report.html",out/"run.json"):
            self.assertNotIn("secret-",p.read_text())
