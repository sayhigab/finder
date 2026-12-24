import csv
import json
from pathlib import Path
import random
import re
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.event_temporal import audit_event_temporal,_directional,FIELDS,THRESHOLDS,MAX_SECONDS
from finder_audit.metadata_report import load_completed_metadata


class TestEventTemporal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.csv=self.root/"events.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self,rows):
        with self.csv.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)

    def test_overlap_boundary_and_missing_clock(self):
        self.write([("private-a","private-g","train","private-clock","10","20"),
                    ("private-b","private-g","test","private-clock","20","30"),
                    ("private-c","private-g","test","private-clock","80","80"),
                    ("private-d","private-g","test","private-other","15","19"),
                    ("private-e","private-g","test","","",""),
                    ("private-f","private-other-group","test","private-clock","15","19")])
        r=audit_event_temporal(self.csv);t=r["temporal_pairs"]["train_test"]
        self.assertEqual(t["same_group_pairs"],4)
        self.assertEqual(t["comparable_pairs"],2)
        self.assertEqual(t["uncomparable_same_group_pairs"],2)
        self.assertEqual(t["first_events_with_comparable"],1)
        self.assertEqual(t["second_events_with_comparable"],2)
        self.assertEqual(t["thresholds"][0]["pairs_within_threshold"],1)
        self.assertEqual(t["thresholds"][1]["pairs_within_threshold"],2)
        self.assertEqual(t["thresholds"][1]["first_events_within_threshold"],1)
        self.assertEqual(t["thresholds"][1]["second_events_within_threshold"],2)
        self.assertEqual(r["counts"]["groups_with_multiple_clock_domains"],1)
        self.assertNotIn("private",json.dumps(r))

    def test_random_exact_counts_against_brute_force(self):
        rng=random.Random(42)
        for _ in range(500):
            a=[tuple(sorted((rng.randrange(0,300_000),rng.randrange(0,300_000)))) for i in range(rng.randrange(1,12))]
            b=[tuple(sorted((rng.randrange(0,300_000),rng.randrange(0,300_000)))) for i in range(rng.randrange(1,12))]
            pairs,support=_directional(a,b)
            for index,t in enumerate(THRESHOLDS):
                direct=[[(max(0,x[0]-y[1],y[0]-x[1])<=t) for y in b] for x in a]
                self.assertEqual(pairs[index],sum(sum(row) for row in direct))
                self.assertEqual(support[index],sum(any(row) for row in direct))
            self.assertEqual(_directional(b,a)[0],pairs)

    def test_large_counts_without_pair_materialization(self):
        a=[(0,1)]*10_000;b=[(1,2)]*10_000
        pairs,support=_directional(a,b)
        self.assertEqual(pairs,[100_000_000]*5)
        self.assertEqual(support,[10_000]*5)

    def test_integer_edge_no_overflow(self):
        self.assertEqual(_directional([(MAX_SECONDS,MAX_SECONDS)],[(MAX_SECONDS-60,MAX_SECONDS-60)])[0],[0,1,1,1,1])
        self.assertEqual(_directional([(0,0)],[(MAX_SECONDS,MAX_SECONDS)])[0],[0]*5)

    def test_invalid_input(self):
        good=("a","g","train","clock","0","1")
        cases=[[],[good,good],[("a","g","bad","clock","0","1")],
               [("a","g","train","clock","","1")],
               [("a","g","train","","0","1")],
               [("a","g","train","clock","2","1")],
               [("a","g","train","clock","01","2")],
               [("a","g","train","clock","-1","2")],
               [("a","g","train","clock","0","9223372036854775808")]]
        for rows in cases:
            self.write(rows)
            with self.assertRaises(ValueError):audit_event_temporal(self.csv)

    def test_cli_report_integrity_and_empty_comparison(self):
        self.write([("private-a","private-g","train","private-clock","0","1"),
                    ("private-b","private-other","test","private-clock","0","1")])
        out=self.root/"out";main(["event-temporal","--metadata",str(self.csv),"--output",str(out),"--report-locale","pt-BR"])
        _,r=load_completed_metadata(out)
        self.assertEqual(r["temporal_pairs"]["train_test"]["comparable_pairs"],0)
        h=(out/"report.html").read_text(encoding="utf-8")
        self.assertIn("Zero pares comparáveis indica ausência de suporte",h)
        self.assertNotIn("private",h)
        self.csv.unlink()
        dest=self.root/"en";main(["render-metadata-report","--run",str(out),"--output",str(dest)])
        self.assertIn("Cross-partition temporal proximity",(dest/"report.html").read_text(encoding="utf-8"))
        with (out/"event_temporal.json").open("a") as f:f.write(" ")
        with self.assertRaises(ValueError):load_completed_metadata(out)

    def test_documented_workflows(self):
        root=Path(__file__).resolve().parents[1]/"docs"
        for name in ("EVENT_TEMPORAL.md","EVENT_TEMPORAL.pt-BR.md"):
            examples=re.findall(r"```csv\n(.*?)```",(root/name).read_text(encoding="utf-8"),re.DOTALL)
            self.assertEqual(len(examples),1)
            self.csv.write_text(examples[0],encoding="utf-8")
            t=audit_event_temporal(self.csv)["temporal_pairs"]["train_test"]
            self.assertEqual(t["same_group_pairs"],3)
            self.assertEqual(t["comparable_pairs"],1)
            self.assertEqual(t["thresholds"][0]["pairs_within_threshold"],0)
            self.assertEqual(t["thresholds"][1]["pairs_within_threshold"],1)

    def test_failed_run_has_no_partial_output(self):
        self.write([("a","g","train","clock","5","2")])
        out=self.root/"fail"
        with self.assertRaises(ValueError):main(["event-temporal","--metadata",str(self.csv),"--output",str(out)])
        self.assertEqual(json.loads((out/"run.json").read_text())["status"],"FAILED")
        self.assertFalse((out/"event_temporal.json").exists())
