import csv
import json
from pathlib import Path
import random
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.event_chronology import audit_event_chronology
from finder_audit.event_temporal import FIELDS


def write(path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(fields); w.writerows(rows)


class LabelSupportTests(unittest.TestCase):
    def test_reference_and_privacy(self):
        rng=random.Random(716)
        with tempfile.TemporaryDirectory() as d:
            m,l=Path(d)/"m.csv",Path(d)/"labels.csv"
            for i in range(220):
                rows=[]
                for j in range(30):
                    start=rng.randrange(100)
                    clock=rng.choice(["c","d",""])
                    rows.append((str(j),str(rng.randrange(3)),
                                 "train" if j<15 else "test" if j<29 else "validation",
                                 clock,start if clock else "",start+rng.randrange(5) if clock else ""))
                labels={r[0]:rng.choice(["A","B","C",""]) for r in rows}
                write(m,FIELDS,rows);write(l,["event_id","label"],labels.items())
                result=audit_event_chronology(m,[2,10,60],l)
                base= audit_event_chronology(m,[2,10,60])
                self.assertEqual(result["gap_summary"],base["gap_summary"])
                test=[r for r in rows if r[2]=="test" and labels[r[0]]]
                def support(gap):
                    pool=[]
                    for tr in rows:
                        if tr[2]!="train" or not tr[3]: continue
                        match=[te for te in rows if te[2]=="test" and te[1]==tr[1] and te[3]==tr[3]]
                        if match and all(te[4]-tr[5]>gap for te in match):pool.append(tr)
                    global_labels={labels[r[0]] for r in pool if labels[r[0]]}
                    local={(r[1],r[3],labels[r[0]]) for r in pool if labels[r[0]]}
                    return pool,global_labels,sum(labels[r[0]] in global_labels for r in test),sum((r[1],r[3],labels[r[0]]) in local for r in test)
                _,_,bg,bl=support(0)
                self.assertEqual(result["label_support"]["known_test_events"],len(test))
                self.assertEqual(result["label_support"]["unknown_test_events"],14-len(test))
                self.assertEqual(result["label_support"]["known_test_events_unknown_clock"],sum(not r[3] for r in test))
                for row in result["label_support"]["gap_summary"]:
                    pool,gl,g,loc=support(row["gap_seconds"])
                    known=sum(bool(labels[r[0]]) for r in pool)
                    self.assertEqual(row["known_retained_train_events"],known)
                    self.assertEqual(row["unknown_retained_train_events"],len(pool)-known)
                    self.assertEqual(row["known_retained_train_labels"],len(gl))
                    self.assertEqual(row["known_test_labels_absent_globally"],len({labels[r[0]] for r in test}-gl))
                    self.assertEqual(row["known_test_events_without_label_globally"],len(test)-g)
                    self.assertEqual(row["known_test_events_without_label_same_domain"],len(test)-loc)
                    self.assertEqual(row["known_test_events_losing_label_globally"],bg-g)
                    self.assertEqual(row["known_test_events_losing_label_same_domain"],bl-loc)
            write(m,FIELDS,[("t","A","train","c",0,1),("v","A","test","c",2,3),("u","A","test","","","")])
            write(l,["event_id","label"],[("t","PRIVATE-LABEL"),("v","PRIVATE-LABEL"),("u","")])
            out=Path(d)/"out"
            main(["event-chronology","--metadata",str(m),"--labels",str(l),"--gap-seconds","0","--gap-seconds","1","--output",str(out),"--report-locale","pt-BR"])
            r=json.loads((out/"event_chronology.json").read_text())
            self.assertEqual([x["known_test_events_without_label_same_domain"] for x in r["label_support"]["gap_summary"]],[0,1])
            self.assertIn("Suporte das classes declaradas",(out/"report.html").read_text())
            for f in ("event_chronology.json","report.html"):
                self.assertNotIn("PRIVATE-LABEL",(out/f).read_text())

    def test_exact_coverage_and_invalid_rows(self):
        with tempfile.TemporaryDirectory() as d:
            m,l=Path(d)/"m.csv",Path(d)/"labels.csv"
            write(m,FIELDS,[("t","A","train","c",0,1),("v","A","test","c",2,3)])
            for rows in ([("t","a")],[("t","a"),("v","b"),("extra","c")],[("t","a"),("t","b"),("v","b")],[("t"," a"),("v","b")]):
                write(l,["event_id","label"],rows)
                with self.assertRaises(ValueError):audit_event_chronology(m,[0],l)
