import csv
import itertools
import json
from pathlib import Path
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.microscopy_acquisition import audit_microscopy_acquisition, FIELDS, _order_summary
from finder_audit.metadata_report import load_completed_metadata


class AcquisitionAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.path=self.root/"selection.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rows):
        with self.path.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)

    def test_disjoint_mixed_single_and_repeated_plate(self):
        self.write([
            ("s-private","a-private","p-private","30","test","B-private"),
            ("s-private","b-private","q-private","10","train","A-private"),
            ("s-private","c-private","q-private","20","test","A-private"),
            ("s-private","d-private","r-private","40","train","B-private"),
            ("single","e-private","p-private","0","test","B-private"),
        ])
        r=audit_microscopy_acquisition(self.path)
        self.assertEqual(r["counts"]["plates_with_repeat_acquisitions"],2)
        self.assertEqual(r["counts"]["cross_split_plates"],1)
        self.assertEqual(r["counts"]["cross_split_sessions"],1)
        all_=r["order_diagnostics"]["all"]
        self.assertEqual(all_["single_label_sessions"],1)
        self.assertEqual(all_["within_session_label_pairs"],1)
        self.assertEqual(all_["disjoint_label_span_pairs"],1)
        self.assertEqual(all_["consecutive_label_changes"],1)
        self.assertNotIn("private",json.dumps(r))

    def test_interleaved_pairs_exhaustive(self):
        # Compare all 3^6 short label sequences against direct pair ordering.
        for labels in itertools.product("ABC",repeat=6):
            rows=[("s",str(i),str(i),i,"train",label) for i,label in enumerate(labels)]
            r=_order_summary(rows)
            pairs=list(itertools.combinations(set(labels),2))
            direct=sum(max(i for i,v in enumerate(labels) if v==a)<min(i for i,v in enumerate(labels) if v==b)
                       or max(i for i,v in enumerate(labels) if v==b)<min(i for i,v in enumerate(labels) if v==a)
                       for a,b in pairs)
            self.assertEqual(r["within_session_label_pairs"],len(pairs))
            self.assertEqual(r["disjoint_label_span_pairs"],direct)
            self.assertEqual(r["multi_label_sessions_with_all_disjoint_spans"],bool(pairs) and direct==len(pairs))

    def test_invalid_ordinal_duplicate_and_plate_label(self):
        a=("s","a","p","0","train","A")
        for rows in ([a,("s","b","q","0","test","B")],
                     [a,("other","a","q","1","test","B")],
                     [a,("s","b","p","1","test","B")],
                     [("s","a","p","01","train","A")],
                     [("s","a","p","9223372036854775808","train","A")],
                     [("s","a","p","-1","train","A")],
                     [("s","a","p","0","other","A")],[]):
            self.write(rows)
            with self.assertRaises(ValueError):audit_microscopy_acquisition(self.path)

    def test_cli_offline_report_and_integrity(self):
        self.write([("s-private","acq-private","plate-private","0","train","label-private"),
                    ("s-private","b-private","q-private","1","test","B-private")])
        out=self.root/"out"
        main(["microscopy-acquisition","--metadata",str(self.path),"--output",str(out),"--report-locale","pt-BR"])
        record,r=load_completed_metadata(out)
        self.assertEqual(r["split_plan"]["split_summary"]["test"]["labels_absent_from_train"],1)
        for path in (out/"report.html",out/"microscopy_acquisition.json"):
            self.assertNotIn("private",path.read_text(encoding="utf-8"))
        self.path.unlink()
        dest=self.root/"en"
        main(["render-metadata-report","--run",str(out),"--output",str(dest)])
        self.assertIn("Acquisition order diagnostics",(dest/"report.html").read_text(encoding="utf-8"))
        with (out/"microscopy_acquisition.json").open("a") as f:f.write(" ")
        with self.assertRaises(ValueError):load_completed_metadata(out)


if __name__=="__main__":
    unittest.main()
