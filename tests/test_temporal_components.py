import csv
import json
from pathlib import Path
import random
import re
import tempfile
import unittest

from finder_audit.cli import main
from finder_audit.event_temporal import FIELDS,MAX_SECONDS
from finder_audit.temporal_components import audit_temporal_components,_components,_direct_crossing
from finder_audit.metadata_report import load_completed_metadata


class TestTemporalComponents(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.csv=self.root/"events.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def write(self,rows):
        with self.csv.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)

    def test_chain_direct_and_transitive_unknown(self):
        self.write([("private-a","private-group","train","private-clock","0","0"),
                    ("private-b","private-group","train","private-clock","60","60"),
                    ("private-c","private-group","test","private-clock","120","120"),
                    ("private-d","private-group","validation","different-clock","60","60"),
                    ("private-e","private-group","test","","",""),
                    ("private-f","different-group","test","private-clock","60","60")])
        report,review=audit_temporal_components(self.csv,60,include_private_review=True)
        c=report["counts"]
        self.assertEqual(c["component_count"],3)
        self.assertEqual(c["cross_split_components"],1)
        self.assertEqual(c["events_in_cross_split_components"],3)
        self.assertEqual(c["events_with_direct_cross_split_neighbor"],2)
        self.assertEqual(c["transitive_only_events"],1)
        self.assertEqual(c["components_with_pairs_beyond_gap"],1)
        self.assertEqual(c["minimum_events_not_retained_in_current_split"],1)
        self.assertEqual(c["events_without_declared_clock"],1)
        self.assertEqual([r[3] for r in review],["cross_partition_transitive","cross_partition_direct","cross_partition_direct",
            "one_partition_component","clock_unknown","one_partition_component"])
        self.assertEqual(review[0][1],review[2][1])
        self.assertEqual(review[4][1],"")
        self.assertNotIn("private-group",str(report))
        self.assertNotIn("private-a",str(report))
        self.assertNotIn("private-clock",str(report))
        self.assertNotIn("private",str(review))
        report2,review2=audit_temporal_components(self.csv,60)
        self.assertEqual(report,report2)
        self.assertIsNone(review2)

    def test_all_unknown_no_inferred_singletons(self):
        self.write([("a","g","train","","",""),("b","g","test","","","")])
        r,_=audit_temporal_components(self.csv,60)
        self.assertEqual(r["counts"]["component_count"],0)
        self.assertEqual(r["counts"]["events_without_declared_clock"],2)

    def test_nested_long_interval_and_integer_edge(self):
        rows=[(0,100,1,"train"),(10,11,2,"train"),(99,101,3,"test")]
        self.assertEqual(len(list(_components(rows,0))),1)
        self.assertEqual(_direct_crossing(rows,0),{1,3})
        huge=[(MAX_SECONDS-60,MAX_SECONDS-60,1,"train"),(MAX_SECONDS,MAX_SECONDS,2,"test")]
        self.assertEqual(len(list(_components(huge,60))),1)
        self.assertEqual(_direct_crossing(huge,60),{1,2})

    def test_random_against_graph_traversal(self):
        rng=random.Random(42)
        for _ in range(500):
            rows=[]
            for i in range(rng.randrange(1,15)):
                a,b=sorted((rng.randrange(1000),rng.randrange(1000)))
                rows.append((a,b,i,rng.choice(("train","validation","test"))))
            gap=rng.randrange(200)
            links={r[2]:set() for r in rows};direct=set()
            for i,a in enumerate(rows):
                for b in rows[i+1:]:
                    if max(0,a[0]-b[1],b[0]-a[1])<=gap:
                        links[a[2]].add(b[2]);links[b[2]].add(a[2])
                        if a[3]!=b[3]:direct.update((a[2],b[2]))
            expected=set()
            while links:
                start=next(iter(links));todo=[start];seen=set()
                while todo:
                    i=todo.pop()
                    if i in seen:continue
                    seen.add(i);todo.extend(links[i]-seen)
                expected.add(frozenset(seen))
                for i in seen:del links[i]
            actual=list(_components(rows,gap))
            self.assertEqual({frozenset(r[2] for r in c) for c in actual},expected)
            self.assertEqual(set().union(*(_direct_crossing(c,gap) for c in actual)),direct)

    def test_large_dense_component_no_edges_materialized(self):
        rows=[(0,1,i,"train" if i%2 else "test") for i in range(20_000)]
        components=list(_components(rows,0))
        self.assertEqual(len(components),1)
        self.assertEqual(len(_direct_crossing(components[0],0)),len(rows))

    def test_cli_private_review_and_rerender(self):
        self.write([("private-a","private-g","train","private-clock","0","1"),
                    ("private-b","private-g","test","private-clock","1","2")])
        out=self.root/"out";before=self.csv.read_bytes()
        main(["event-temporal-components","--metadata",str(self.csv),"--gap-seconds","0","--private-review","--output",str(out),"--report-locale","pt-BR"])
        self.assertEqual(self.csv.read_bytes(),before)
        run,r=load_completed_metadata(out)
        self.assertIn("temporal_component_review.csv",run["artifacts"])
        self.assertEqual(r["counts"]["cross_split_components"],1)
        h=(out/"report.html").read_text(encoding="utf-8")
        self.assertIn("Componentes temporais para revisão",h)
        self.assertNotIn("private",h)
        # The aggregate rerender needs no private queue or input metadata.
        (out/"temporal_component_review.csv").unlink();self.csv.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Temporal components for review",(self.root/"en"/"report.html").read_text(encoding="utf-8"))
        with (out/"temporal_components.json").open("a") as f:f.write(" ")
        with self.assertRaises(ValueError):load_completed_metadata(out)

    def test_bilingual_documented_chain(self):
        root=Path(__file__).resolve().parents[1]/"docs"
        for name in ("TEMPORAL_COMPONENTS.md","TEMPORAL_COMPONENTS.pt-BR.md"):
            source=(root/name).read_text(encoding="utf-8")
            blocks=re.findall(r"```csv\n(.*?)```",source,re.DOTALL)
            self.assertEqual(len(blocks),1)
            self.csv.write_text(blocks[0],encoding="utf-8")
            r,_=audit_temporal_components(self.csv,60)
            self.assertEqual(r["counts"]["component_count"],1)
            self.assertEqual(r["counts"]["cross_split_components"],1)
            self.assertEqual(r["counts"]["events_with_direct_cross_split_neighbor"],2)
            self.assertEqual(r["counts"]["transitive_only_events"],1)
            self.assertEqual(r["counts"]["events_without_declared_clock"],1)

    def test_invalid_and_private_review_not_default(self):
        self.write([("a","g","train","clock","0","1")])
        for value in (-1,MAX_SECONDS+1,False,1.5):
            with self.assertRaises(ValueError):audit_temporal_components(self.csv,value)
        out=self.root/"default"
        main(["event-temporal-components","--metadata",str(self.csv),"--gap-seconds","1","--output",str(out)])
        self.assertFalse((out/"temporal_component_review.csv").exists())
        self.write([("a","g","train","clock","2","1")])
        fail=self.root/"fail"
        with self.assertRaises(ValueError):main(["event-temporal-components","--metadata",str(self.csv),"--gap-seconds","1","--private-review","--output",str(fail)])
        self.assertFalse((fail/"temporal_component_review.csv").exists())
        self.assertEqual(json.loads((fail/"run.json").read_text())["status"],"FAILED")
