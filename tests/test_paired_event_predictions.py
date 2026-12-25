import csv
import json
from pathlib import Path
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.paired_event_predictions import audit_paired_event_predictions
from finder_audit.metadata_report import load_completed_metadata


def write(path, header, rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)


class PairedEventPredictionTests(unittest.TestCase):
    def test_exact_join_order_and_private_report(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.csv";a=root/"a.csv";b=root/"b.csv"
            meta=[("secret-x","secret-site","secret-class"),("secret-y","secret-site","secret-class"),("secret-z","another","other")]
            write(m,("event_id","stratum","label"),meta)
            write(a,("event_id","prediction"),[("secret-z","other"),("secret-y","secret-class"),("secret-x","outside")])
            write(b,("event_id","prediction"),[("secret-x","secret-class"),("secret-z","outside"),("secret-y","secret-class")])
            report=audit_paired_event_predictions(m,a,b)
            self.assertEqual(report["paired_test"]["first_correct"],2)
            self.assertEqual(report["paired_test"]["second_correct"],2)
            self.assertEqual(report["paired_test"]["first_only_correct"],1)
            self.assertEqual(report["paired_test"]["second_only_correct"],1)
            self.assertEqual(report["paired_test"]["first_macro_stratum_accuracy"],.75)
            self.assertEqual(report["paired_test"]["second_macro_stratum_accuracy"],.5)
            out=root/"out"
            main(["paired-event-predictions","--metadata",str(m),"--first",str(a),"--second",str(b),"--output",str(out),"--report-locale","pt-BR"])
            record,loaded=load_completed_metadata(out)
            self.assertEqual(loaded,report)
            self.assertEqual(record["metadata_source_sha256"],report["source_sha256"])
            self.assertIn("Previsões pareadas por evento",(out/"report.html").read_text())
            self.assertIn("-25,0000",(out/"report.html").read_text())
            for f in ("paired_event_predictions.json","report.html","run.json"):
                self.assertNotIn("secret-", (out/f).read_text())
            # Render from verified aggregate even after all source CSVs are removed.
            for f in (m,a,b):f.unlink()
            main(["render-metadata-report","--run",str(out),"--output",str(root/"en")])
            self.assertIn("Paired event predictions",(root/"en"/"report.html").read_text())
            (out/"paired_event_predictions.json").write_text("{}")
            with self.assertRaises(ValueError):load_completed_metadata(out)

    def test_rejects_missing_extra_duplicate_malformed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.csv";a=root/"a.csv";b=root/"b.csv"
            write(m,("event_id","stratum","label"),[("a","g","x"),("b","g","y")])
            write(a,("event_id","prediction"),[("a","x"),("b","y")])
            for rows in ([("a","x")],[("a","x"),("b","y"),("c","z")],[("a","x"),("a","x"),("b","y")],
                         [("a",""),("b","y")],[("a"," x"),("b","y")],[("a","x","extra"),("b","y")]):
                write(b,("event_id","prediction"),rows)
                with self.assertRaises(ValueError):audit_paired_event_predictions(m,a,b)
            write(b,("event_id","prediction"),[("a","x"),("b","y")])
            write(m,("event_id","stratum","label"),[("a","g","x"),("a","g","y")])
            with self.assertRaises(ValueError):audit_paired_event_predictions(m,a,b)

    def test_bounded_strata(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.csv";a=root/"a.csv";b=root/"b.csv"
            write(m,("event_id","stratum","label"),[(str(i),str(i),"a") for i in range(1001)])
            for f in (a,b):write(f,("event_id","prediction"),[(str(i),"a") for i in range(1001)])
            with self.assertRaisesRegex(ValueError,"1,000"):audit_paired_event_predictions(m,a,b)

    def test_input_budgets_and_exact_encoding(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.csv";a=root/"a.csv";b=root/"b.csv"
            m.write_bytes(b"\xef\xbb\xbfevent_id,stratum,label\na,g,X\nb,g,x\n")
            write(a,("event_id","prediction"),[("a","x"),("b","x")])
            write(b,("event_id","prediction"),[("a","X"),("b","X")])
            r=audit_paired_event_predictions(m,a,b)["paired_test"]
            self.assertEqual((r["first_only_correct"],r["second_only_correct"]),(1,1))
            with patch("finder_audit.paired_event_predictions.MAX_EVENTS",1):
                with self.assertRaisesRegex(ValueError,"100,000"):audit_paired_event_predictions(m,a,b)
            with patch("finder_audit.paired_event_predictions.MAX_BYTES",5):
                with self.assertRaisesRegex(ValueError,"64 MiB"):audit_paired_event_predictions(m,a,b)
            b.write_bytes(b"event_id,prediction\na,\xff\nb,x\n")
            with self.assertRaises(ValueError):audit_paired_event_predictions(m,a,b)

    def test_opt_in_class_support_and_offline_render(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=root/"m.csv";a=root/"a.csv";b=root/"b.csv"
            write(m,("event_id","stratum","label"),[("id-private-"+str(i),"site-private","label-private-"+("m" if i<9 else "n")) for i in range(10)])
            write(a,("event_id","prediction"),[("id-private-"+str(i),"label-private-"+("m" if i<9 else "n")) for i in range(10)])
            write(b,("event_id","prediction"),[("id-private-"+str(i),"label-private-m") for i in range(10)])
            default=audit_paired_event_predictions(m,a,b)
            enabled=audit_paired_event_predictions(m,a,b,class_support=True)
            self.assertEqual(default,{k:v for k,v in enabled.items() if k!="class_support"})
            self.assertEqual(enabled["class_support"]["second_balanced_accuracy"],.5)
            self.assertTrue(enabled["class_support"]["second_single_prediction_on_multiclass_truth"])
            out=root/"out"
            main(["paired-event-predictions","--metadata",str(m),"--first",str(a),"--second",str(b),"--class-support","--output",str(out),"--report-locale","pt-BR"])
            record,loaded=load_completed_metadata(out)
            self.assertEqual(loaded,enabled)
            self.assertIn("Suporte por classe e acurácia balanceada",(out/"report.html").read_text())
            for f in ("report.html","paired_event_predictions.json","run.json"):
                self.assertNotIn("-private", (out/f).read_text())
            for f in (m,a,b): f.unlink()
            main(["render-metadata-report","--run",str(out),"--output",str(root/"en")])
            self.assertIn("Class support and balanced accuracy",(root/"en"/"report.html").read_text())
