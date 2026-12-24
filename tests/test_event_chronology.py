import csv
import json
from pathlib import Path
import random
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.event_chronology import audit_event_chronology
from finder_audit.event_temporal import FIELDS,MAX_SECONDS


class ChronologyTests(unittest.TestCase):
    def write(self,root,rows):
        path=Path(root)/"metadata.csv"
        with path.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)
        return path

    def test_boundary_unknown_and_unsupported(self):
        rows=[("early","A","train","c",0,10),("equal","A","train","c",11,40),
              ("touch","A","train","c",80,100),("straddle","A","train","c",90,110),
              ("at","A","train","c",100,100),("later","A","train","c",120,130),
              ("test1","A","test","c",100,120),("test2","A","test","c",150,160),
              ("different_clock","A","train","d",0,1),
              ("unknown_train","A","train","","",""),("unknown_test","A","test","","",""),
              ("other","B","test","c",100,110),("validation","A","validation","c",50,60)]
        with tempfile.TemporaryDirectory() as d:
            m=self.write(d,rows)
            r=audit_event_chronology(m,[60,0,90,59])
            c=r["counts"]
            self.assertEqual(c["train_events"],8)
            self.assertEqual(c["train_strictly_before"],2)
            self.assertEqual(c["train_straddle_or_touch"],2)
            self.assertEqual(c["train_later_or_at_cutoff"],2)
            self.assertEqual(c["train_without_comparable_test"],1)
            self.assertEqual(c["train_unknown_clock"],1)
            self.assertEqual(c["test_unknown_clock"],1)
            self.assertEqual(c["test_without_comparable_train"],1)
            self.assertEqual(c["test_events_with_strict_train"],2)
            self.assertEqual([x["retained_train_events"] for x in r["gap_summary"]],[2,2,1,0])
            self.assertEqual([x["fixed_test_events"] for x in r["gap_summary"]],[4]*4)
            self.assertEqual([x["test_events_with_retained_train"] for x in r["gap_summary"]],[2,2,2,0])
            self.assertEqual(r["gap_summary"][-1]["test_domains_losing_strict_train"],1)

    def test_random_explicit_reference(self):
        rng=random.Random(441)
        with tempfile.TemporaryDirectory() as d:
            for run in range(300):
                rows=[]
                for i in range(20):
                    start=rng.randrange(0,100)
                    split="train" if i<11 else "test" if i<19 else "validation"
                    rows.append((str(i),str(rng.randrange(3)),split,str(rng.randrange(2)),start,start+rng.randrange(6)))
                m=self.write(d,rows)
                actual=audit_event_chronology(m,[0,1,5,30])["gap_summary"]
                for result in actual:
                    gap=result["gap_seconds"]
                    retained=[]
                    for tr in rows[:11]:
                        matching=[te for te in rows[11:19] if te[1]==tr[1] and te[3]==tr[3]]
                        if matching and all(te[4]-tr[5]>gap for te in matching):
                            retained.append(tr)
                    test_support=[te for te in rows[11:19] if any(te[1]==tr[1] and te[3]==tr[3] for tr in retained)]
                    self.assertEqual(result["retained_train_events"],len(retained))
                    self.assertEqual(result["test_events_with_retained_train"],len(test_support))
                    self.assertEqual(result["test_domains_with_retained_train"],len({(r[1],r[3]) for r in test_support}))
                    self.assertEqual(result["test_groups_with_retained_train"],len({r[1] for r in test_support}))

    def test_invalid_and_large_exact_seconds(self):
        with tempfile.TemporaryDirectory() as d:
            m=self.write(d,[("t","A","train","c",0,0),("v","A","test","c",MAX_SECONDS,MAX_SECONDS)])
            r=audit_event_chronology(m,[MAX_SECONDS-1,MAX_SECONDS])
            self.assertEqual([x["retained_train_events"] for x in r["gap_summary"]],[1,0])
            for gaps in ([],[-1],[True],[0,0],[MAX_SECONDS+1],list(range(33))):
                with self.assertRaises(ValueError):
                    audit_event_chronology(m,gaps)
            for rows in ([("t","A","train","c",0,1)],
                         [("t","A","train","c",2,1),("v","A","test","c",4,5)],
                         [("t","A","train","",0,1),("v","A","test","c",4,5)]):
                with self.assertRaises(ValueError):
                    audit_event_chronology(self.write(d,rows),[0])

    def test_cli_and_report_privacy(self):
        with tempfile.TemporaryDirectory() as d:
            m=self.write(d,[("sensitive-key","private-group","train","clock",1,2),
                            ("private-test","private-group","test","clock",3,4)])
            out=Path(d)/"out"
            main(["event-chronology","--metadata",str(m),"--gap-seconds","0","--gap-seconds","1",
                  "--output",str(out),"--report-locale","pt-BR"])
            for filename in ("event_chronology.json","report.html"):
                content=(out/filename).read_text()
                self.assertNotIn("private-group",content)
                self.assertNotIn("sensitive-key",content)
            self.assertIn("Cronologia de teste fixo",(out/"report.html").read_text())
            self.assertIn("event_chronology.json",json.loads((out/"run.json").read_text())["artifacts"])
            main(["render-metadata-report","--run",str(out),"--output",str(Path(d)/"en")])
            self.assertIn("Fixed-test chronology",(Path(d)/"en"/"report.html").read_text())
