import csv
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from finder_audit.cli import main
from finder_audit.candidate_support import audit_candidate_support, summarize_candidates, _clock_table
from finder_audit.core import load_manifest
from finder_audit.provenance import file_sha256


class CandidateSupportTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.manifest=self.root/"manifest.csv"
        self.scan=self.root/"scan"
        self.clock=self.root/"clock.csv"
        metadata=[("A","one","train"),("A","one","train"),("B","one","train"),
                  ("A","one","test"),("A","two","test"),("B","two","test")]
        with self.manifest.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(("image","label","split","group","sequence","x0","y0","x1","y1"))
            for i,(group,seq,split) in enumerate(metadata):
                path=self.root/f"frame{i}.png"
                Image.new("RGB",(20,20),(i*30,40,50)).save(path)
                w.writerow((path.name,"animal",split,group,seq,0,0,20,20))
        self.clock.write_text("group,sequence,clock_id,start_seconds,end_seconds\n"
                             "A,one,c,0,10\nA,two,c,70,80\nB,one,c,0,10\nB,two,,,\n",encoding="utf-8")
        main(["scan","--manifest",str(self.manifest),"--output",str(self.scan)])
        self.review=self.root/"edited.csv"
        with (self.scan/"review.csv").open(newline="",encoding="utf-8") as f:
            reader=csv.DictReader(f);fields=reader.fieldnames;rows=list(reader)
        for row in rows:
            if (row["first_sample"],row["second_sample"])==("1","5"):
                row["decision"]="distinct"
            elif (row["first_sample"],row["second_sample"])==("2","5"):
                row["decision"]="uncertain"
        with self.review.open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)

    def test_complete_scope(self):
        result=audit_candidate_support(self.scan,self.manifest,self.review,self.clock)
        self.assertTrue(result["search_complete"])
        self.assertEqual(result["frame_pairs"]["pairs"],9)
        self.assertEqual(result["distinct_event_pairs"]["pairs"],5)
        self.assertEqual(result["same_event_frame_pairs"],2)
        self.assertEqual(result["same_events_with_candidates"],1)
        self.assertEqual(result["declared_events"],4)
        self.assertEqual(result["participating_events"],4)
        self.assertEqual(result["frame_pairs"]["clock_support"],
                         {"comparable":2,"different_group":4,"same_event":2,"unknown_clock":1})
        self.assertEqual(result["distinct_event_pairs"]["clock_support"],
                         {"comparable":1,"different_group":3,"unknown_clock":1})
        self.assertEqual(result["distinct_event_pairs"]["decisions"]["mixed"],1)
        self.assertEqual(result["frame_pairs"]["within_threshold"][1]["pairs"],2)
        self.assertEqual(result["distinct_event_pairs"]["within_threshold"][1]["pairs"],1)
        self.assertEqual(result["frame_pairs"]["within_threshold"][0]["pairs"],0)
        self.assertEqual(result["source_sha256"]["review"],file_sha256(self.review))
        no_clock=audit_candidate_support(self.scan,self.manifest)
        self.assertEqual(no_clock["frame_pairs"]["decisions"]["unreviewed"],9)
        self.assertEqual(no_clock["frame_pairs"]["clock_support"]["clock_not_supplied"],3)

    def test_cli_bilingual_and_rerender(self):
        out=self.root/"support"
        main(["candidate-support","--run",str(self.scan),"--manifest",str(self.manifest),
              "--review",str(self.review),"--clock",str(self.clock),"--output",str(out),"--report-locale","pt-BR"])
        html=(out/"report.html").read_text()
        self.assertIn("Suporte de candidatos por evento",html)
        self.assertIn("Pares de eventos distintos",html)
        self.assertNotIn(str(self.root),html)
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"render")])
        self.assertIn("Candidate support by event",(self.root/"render"/"report.html").read_text())
        self.assertIn("candidate_support.json",json.loads((out/"run.json").read_text())["artifacts"])

    def test_changed_inputs_and_bad_clock(self):
        original=self.clock.read_text()
        for value in (original.replace("B,two,,,\n",""),original+"B,two,,,\n",
                      original.replace("B,two,,,","B,two,c,,1"),original.replace("70,80","80,70")):
            self.clock.write_text(value)
            with self.assertRaises(ValueError):
                audit_candidate_support(self.scan,self.manifest,clock=self.clock)
        self.review.write_text(self.review.read_text().splitlines()[0]+"\n")
        with self.assertRaises(ValueError):
            audit_candidate_support(self.scan,self.manifest,review=self.review)
        scan=self.scan/"scan.json";raw=scan.read_bytes()
        scan.write_bytes(raw+b" ")
        with self.assertRaises(ValueError):
            audit_candidate_support(self.scan,self.manifest)
        scan.write_bytes(raw)
        Image.new("RGB",(20,20),(255,0,0)).save(self.root/"frame0.png")
        with self.assertRaises(ValueError):
            audit_candidate_support(self.scan,self.manifest)

    def test_incomplete_scope_and_geometry_progress(self):
        partial=self.root/"partial"
        main(["scan","--manifest",str(self.manifest),"--near-max-matches","1","--output",str(partial)])
        result=audit_candidate_support(partial,self.manifest)
        self.assertFalse(result["search_complete"])
        self.assertEqual(result["frame_pairs"]["pairs"],1)
        samples=load_manifest(self.manifest)
        near={"algorithm":"sift_homography_v1","total_cross_split_pairs":9,"processed_pairs":3,
              "search_complete":False,"candidates":[]}
        self.assertEqual(summarize_candidates(samples,near,[])["search_progress"],{"unit":"cross_split_pairs","processed":3,"total":9})
        near["search_complete"]=True
        with self.assertRaises(ValueError):
            summarize_candidates(samples,near,[])

    def test_duplicate_measurement_pair_rejected(self):
        near=json.loads((self.scan/"scan.json").read_text())["near_duplicates"]
        near["candidates"].append(dict(near["candidates"][0],hamming_distance=1))
        with self.assertRaises(ValueError):
            summarize_candidates(load_manifest(self.manifest),near,["unreviewed"]*len(near["candidates"]))

    def test_real_geometry_scan_and_clock_collision(self):
        try:
            import cv2
        except ImportError:
            self.skipTest("geometry extra not installed")
        out=self.root/"geometry"
        main(["scan-geometry","--manifest",str(self.manifest),"--max-pairs","3","--output",str(out)])
        actual=audit_candidate_support(out,self.manifest,clock=self.clock)
        self.assertFalse(actual["search_complete"])
        self.assertEqual(actual["search_progress"],{"unit":"cross_split_pairs","processed":3,"total":9})
        # Even identical local clock names in different groups are not comparable.
        self.clock.write_text(self.clock.read_text().replace("B,two,,,","B,two,c,0,10"))
        actual=audit_candidate_support(self.scan,self.manifest,clock=self.clock)
        self.assertEqual(actual["frame_pairs"]["clock_support"]["different_group"],4)
        self.assertEqual(actual["frame_pairs"]["clock_support"]["comparable"],3)
        self.clock.write_text(self.clock.read_text().replace("A,two,c","A,two,other"))
        actual=audit_candidate_support(self.scan,self.manifest,clock=self.clock)
        self.assertEqual(actual["frame_pairs"]["clock_support"]["different_clock"],2)
