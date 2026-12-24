import csv
import json
import re
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata
from finder_audit.sequence_scores import audit_sequence_scores,EVENT_FIELDS,FRAME_FIELDS,SCORE_FIELDS


class TestSequenceScores(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.files=[self.root/name for name in ("events.csv","frames.csv","scores.csv","classes.json")]
        self.events=[("private-e1","private-g1","train","private-class-a"),
                     ("private-e2","private-g1","test","private-class-a"),
                     ("private-e3","private-g2","test","private-class-b"),
                     ("private-e4","private-g3","validation","private-class-b")]
        self.frames=[("private-f1","private-e1"),("private-f2","private-e2"),
                     ("private-f3","private-e2"),("private-f4","private-e3"),("private-f5","private-e4")]
        self.scores=[("private-f1","[0.9,0.1]"),("private-f2","[0.9,0.1]"),
                     ("private-f3","[0.3,0.7]"),("private-f4","[0.7,0.3]"),("private-f5","[0.1,0.9]")]
        self.write()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self):
        for path,header,rows in zip(self.files,(EVENT_FIELDS,FRAME_FIELDS,SCORE_FIELDS),(self.events,self.frames,self.scores)):
            with path.open("w",newline="",encoding="utf-8") as f:
                w=csv.writer(f);w.writerow(header);w.writerows(rows)
        self.files[3].write_text(json.dumps({"schema_version":1,"labels":["private-class-a","private-class-b"]}))

    def audit(self):
        return audit_sequence_scores(*self.files)

    def args(self,out):
        return ["sequence-scores","--metadata",str(self.files[0]),"--frames",str(self.files[1]),
                "--scores",str(self.files[2]),"--class-order",str(self.files[3]),"--output",str(out),"--report-locale","pt-BR"]

    def test_event_only_metrics_known_and_new(self):
        r=self.audit()
        self.assertEqual(r["counts"]["event_records"],4)
        self.assertEqual(r["counts"]["frame_records"],5)
        self.assertEqual(r["counts"]["cross_split_groups"],1)
        self.assertEqual(r["counts"]["multi_frame_events"],1)
        m=r["metrics_by_scope"]
        self.assertAlmostEqual(m["test"]["event_accuracy"],.5)
        self.assertAlmostEqual(m["test_known_groups"]["event_accuracy"],1.)
        self.assertAlmostEqual(m["test_new_groups"]["event_accuracy"],0.)
        self.assertEqual(m["test_new_groups"]["labels_absent_from_train"],1)
        self.assertEqual(m["test_known_groups"]["frame_records"],2)
        self.assertIsNone(m["validation_known_groups"]["event_accuracy"])
        self.assertNotIn("private",json.dumps(r))
        self.events.reverse();self.frames.reverse();self.scores.reverse();self.write()
        changed=self.audit()
        self.assertEqual(r["metrics_by_scope"],changed["metrics_by_scope"])
        self.assertNotEqual(r["source_sha256"],changed["source_sha256"])

    def test_bad_membership_and_probabilities(self):
        original=(self.events[:],self.frames[:],self.scores[:])
        cases=[
            (original[0]+[original[0][0]],original[1],original[2]),
            (original[0],original[1]+[original[1][0]],original[2]),
            (original[0],original[1][1:],original[2]),
            (original[0],original[1],original[2][1:]),
            (original[0],original[1],original[2]+[("private-extra","[0.5,0.5]")]),
            (original[0],original[1],original[2]+[original[2][0]]),
        ]
        for value in ("[true,0]","[NaN,0]","[1.1,-0.1]","[0.4,0.4]","[0.5]","[[0.5],0.5]","[1e999,0]"):
            cases.append((original[0],original[1],[(original[2][0][0],value)]+original[2][1:]))
        for self.events,self.frames,self.scores in cases:
            self.write()
            with self.assertRaises(ValueError):self.audit()

    def test_class_order_and_budgets(self):
        self.files[3].write_text('{"schema_version":1,"labels":["a","a"]}')
        with self.assertRaises(ValueError):self.audit()
        self.write()
        with patch("finder_audit.sequence_scores.MAX_SCORE_CELLS",8):
            with self.assertRaisesRegex(ValueError,"cell budget"):self.audit()
        self.files[3].write_text('{"schema_version":1,"schema_version":1,"labels":["a","b"]}')
        with self.assertRaises(ValueError):self.audit()

    def test_cli_artifact_integrity_and_offline_rerender(self):
        out=self.root/"out"
        main(self.args(out))
        run,r=load_completed_metadata(out)
        self.assertEqual(run["metadata_source_sha256"],r["source_sha256"])
        for f in self.files:f.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Whole-event prediction evaluation",(self.root/"en"/"report.html").read_text(encoding="utf-8"))
        self.assertIn("Teste · grupos novos",(out/"report.html").read_text(encoding="utf-8"))
        for f in (out/"sequence_scores.json",out/"report.html"):
            self.assertNotIn("private",f.read_text(encoding="utf-8"))
        with (out/"sequence_scores.json").open("a") as f:f.write(" ")
        with self.assertRaises(ValueError):load_completed_metadata(out)

    def test_documented_examples(self):
        docs=Path(__file__).resolve().parents[1]/"docs"
        for locale,name in (("en","SEQUENCE_PREDICTIONS.md"),("pt","SEQUENCE_PREDICTIONS.pt-BR.md")):
            text=(docs/name).read_text(encoding="utf-8")
            blocks=re.findall(r"```(?:csv|json)\n(.*?)```",text,re.DOTALL)
            self.assertEqual(len(blocks),4)
            d=self.root/locale;d.mkdir()
            paths=[d/name for name in ("events.csv","frames.csv","scores.csv","classes.json")]
            for path,block in zip(paths,blocks):path.write_text(block,encoding="utf-8")
            report=audit_sequence_scores(*paths)
            m=report["metrics_by_scope"]
            self.assertEqual(m["test"]["event_records"],2)
            self.assertEqual(m["test"]["frame_records"],3)
            self.assertEqual(m["test"]["event_accuracy"],.5)
            self.assertEqual(m["test_known_groups"]["event_accuracy"],1.)
            self.assertEqual(m["test_new_groups"]["event_accuracy"],0.)

    def test_failed_run_no_partial_results(self):
        self.scores.pop();self.write();out=self.root/"failure"
        with self.assertRaises(ValueError):main(self.args(out))
        self.assertEqual(json.loads((out/"run.json").read_text())["status"],"FAILED")
        self.assertFalse((out/"sequence_scores.json").exists())
        self.assertFalse((out/"report.html").exists())
