import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw
from finder_audit.core import Sample
from finder_audit.geometric_duplicates import geometric_candidates, MAX_SAMPLES
from finder_audit.dataset_scan import scan_geometry, write_scan
from finder_audit.review import summarize_review

try:
    import cv2
except ImportError:
    cv2=None


def texture(seed):
    rng=np.random.default_rng(seed)
    im=Image.new("RGB",(400,320),"#e9e9e9")
    d=ImageDraw.Draw(im)
    for _ in range(150):
        x,y=rng.integers(0,300),rng.integers(0,250)
        w,h=rng.integers(10,65),rng.integers(10,65)
        color=tuple(int(v) for v in rng.integers(0,255,3))
        d.rectangle((x,y,x+w,y+h),fill=color,outline="black",width=2)
        d.line((x,y+h,x+w,y),fill="white",width=2)
    return im


@unittest.skipUnless(cv2 is not None,"OpenCV geometry extra not installed")
class GeometryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        source=texture(42)
        cases=[("original","train",source),("edited","test",
                source.crop((70,40,365,290)).rotate(25,expand=True).resize((350,350))),
               ("different","test",texture(43)),("blank","validation",Image.new("RGB",(400,320)))]
        self.samples=[]
        for name,split,im in cases:
            path=self.root/(name+".png")
            im.save(path)
            self.samples.append(Sample(path,"label",split,name,name,(0,0,*im.size)))

    def test_crop_rotation_shared_region_without_hash_prefilter(self):
        result=geometric_candidates(self.samples)
        self.assertTrue(result["search_complete"])
        self.assertEqual(result["total_cross_split_pairs"],5)
        self.assertEqual(result["processed_pairs"],5)
        self.assertEqual(result["featureless_pairs"],3)
        self.assertEqual(result["images_without_descriptors"],1)
        pairs={(x["first_sample"],x["second_sample"]) for x in result["candidates"]}
        self.assertIn((1,2),pairs)
        self.assertNotIn((1,3),pairs)
        self.assertEqual(result,geometric_candidates(self.samples))

    def test_budget_and_no_feature_cases(self):
        r=geometric_candidates(self.samples,max_pairs=1)
        self.assertFalse(r["search_complete"])
        self.assertEqual(r["stop_reason"],"pair_budget")
        self.assertEqual(r["processed_pairs"],1)
        with self.assertRaisesRegex(ValueError,"budgets"):
            geometric_candidates(self.samples,max_pairs=0)
        with self.assertRaisesRegex(ValueError,"2,000"):
            geometric_candidates(self.samples[:1]*(MAX_SAMPLES+1))
        with patch("finder_audit.geometric_duplicates.MAX_PIXELS",10):
            with self.assertRaisesRegex(ValueError,"pixels"):
                geometric_candidates(self.samples)
        with patch("finder_audit.geometric_duplicates.match_features",
                   return_value={"mutual_matches":10,"inliers":10,"inlier_fraction":1.,
                                 "first_coverage":.5,"second_coverage":.5}):
            r=geometric_candidates(self.samples,max_matches=1)
        self.assertFalse(r["search_complete"])
        self.assertEqual(r["stop_reason"],"match_budget")

    def test_cli_and_review_tamper_detection(self):
        manifest=self.root/"manifest.csv"
        with manifest.open("w",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
            for s in self.samples:
                writer.writerow([s.path.name,s.label,s.split,s.group,s.sequence,*s.box])
        output=self.root/"scan"
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        command=[sys.executable,"-m","finder_audit","scan-geometry","--manifest",
                 str(manifest),"--output",str(output)]
        run=subprocess.run(command,cwd=repo,env=env,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        record=json.loads((output/"run.json").read_text())
        self.assertEqual(record["status"],"FINISHED")
        data=json.loads((output/"scan.json").read_text())
        self.assertNotIn("original.png",json.dumps(data))
        self.assertEqual(data["near_duplicates"]["algorithm"],"sift_homography_v1")
        with (output/"review.csv").open() as f:
            rows=list(csv.DictReader(f))
        self.assertTrue(rows)
        rows[0]["decision"]="duplicate"
        amended=self.root/"edited.csv"
        def save():
            with amended.open("w",newline="") as f:
                writer=csv.DictWriter(f,fieldnames=list(rows[0]))
                writer.writeheader(); writer.writerows(rows)
        save()
        result=summarize_review(output/"scan.json",amended)
        self.assertEqual(result["decision_counts"]["duplicate"],1)
        review=subprocess.run([sys.executable,"-m","finder_audit","review","--scan",str(output/"scan.json"),
            "--review",str(amended),"--output",str(self.root/"review")],cwd=repo,env=env,capture_output=True,text=True)
        self.assertEqual(review.returncode,0,review.stderr)
        rows[0]["inliers"]="999"
        save()
        with self.assertRaisesRegex(ValueError,"Changed"):
            summarize_review(output/"scan.json",amended)
