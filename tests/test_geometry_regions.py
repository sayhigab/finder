import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw
import numpy as np
from finder_audit.core import Sample
from finder_audit.geometric_duplicates import (geometric_candidates, normalize_regions,
    features, _safe_keypoint, match_features, match_support_regions)
from finder_audit.dataset_scan import scan_geometry
from finder_audit.review import summarize_review

try:
    import cv2
except ImportError:
    cv2=None

REGION=(0,.78,1,1)


def overlay(seed):
    rng=np.random.default_rng(seed)
    image=Image.new("RGB",(640,132),"white")
    d=ImageDraw.Draw(image)
    for _ in range(90):
        x,y=int(rng.integers(4,610)),int(rng.integers(4,110))
        w,h=int(rng.integers(4,26)),int(rng.integers(4,20))
        d.rectangle((x,y,x+w,y+h),fill="black",outline="black")
        d.line((x,y+h,x+w,y),fill="white",width=2)
    return image


def scene(seed):
    rng=np.random.default_rng(seed)
    im=Image.new("RGB",(640,600),"#888888")
    d=ImageDraw.Draw(im)
    for _ in range(30):
        x,y=int(rng.integers(10,560)),int(rng.integers(10,390))
        w,h=int(rng.integers(20,65)),int(rng.integers(20,65))
        color=tuple(int(v) for v in rng.integers(30,225,3))
        d.rectangle((x,y,x+w,y+h),fill=color,outline="black",width=3)
        d.line((x,y+h,x+w,y),fill="white",width=2)
    return im


class RectangleValidation(unittest.TestCase):
    def test_explicit_validation(self):
        self.assertEqual(normalize_regions([REGION]),(REGION,))
        for bad in ([(0,0,1,1)],[(0,0,0,1)],[(0,0,1,2)],[(0,float("nan"),1,1)],
                    [("0",.8,1,1)],[(0,.9,1,1)]*5,[(0,.7,1,1)]*2):
            with self.assertRaises(ValueError):
                normalize_regions(bad)

    def test_support_near_boundary(self):
        self.assertFalse(_safe_keypoint(SimpleNamespace(pt=(50,85),size=2),[(0,90,100,100)]))
        self.assertTrue(_safe_keypoint(SimpleNamespace(pt=(50,20),size=2),[(0,90,100,100)]))


@unittest.skipUnless(cv2 is not None,"OpenCV geometry extra not installed")
class RegionTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        a,b=scene(43),scene(51)
        base=a.copy()
        a.paste(overlay(42),(0,468))
        b.paste(overlay(42),(0,468))
        base.paste(overlay(19),(0,468))
        self.rows=[]
        for name,im,split in (("a",a,"train"),("b",b,"test"),("copy",base,"test")):
            path=self.root/(name+".png")
            im.save(path)
            self.rows.append(Sample(path,"label",split,name,name,(0,0,*im.size)))

    def test_overlay_and_copy(self):
        original=[hashlib.sha256(s.path.read_bytes()).hexdigest() for s in self.rows]
        raw=geometric_candidates(self.rows)
        masked=geometric_candidates(self.rows,exclude_regions=[REGION])
        get=lambda r:{(p["first_sample"],p["second_sample"]) for p in r["candidates"]}
        self.assertIn((1,2),get(raw))
        self.assertNotIn((1,2),get(masked))
        self.assertIn((1,3),get(masked))
        self.assertTrue(masked["search_complete"])
        self.assertEqual(masked["processed_pairs"],raw["processed_pairs"])
        self.assertAlmostEqual(masked["exclusion"]["max_resized_excluded_fraction"],.22,places=2)
        self.assertEqual(original,[hashlib.sha256(s.path.read_bytes()).hexdigest() for s in self.rows])
        self.assertNotIn("exclusion",raw)
        self.assertEqual(scan_geometry(self.rows)["split_leakage"],
                         scan_geometry(self.rows,exclude_regions=[REGION])["split_leakage"])

    def test_excluded_pixels_cannot_change_retained_features(self):
        # Same scene, different excluded contents: after neutralization the
        # retained SIFT representations must be identical.
        d=cv2.SIFT_create(nfeatures=256)
        a=features(self.rows[0].path,cv2,d,[REGION])
        b=features(self.rows[2].path,cv2,d,[REGION])
        self.assertIsNotNone(a.descriptors)
        self.assertTrue(np.array_equal(a.descriptors,b.descriptors))
        self.assertTrue(np.array_equal(a.points,b.points))

    def test_candidate_region_support_is_diagnostic_only(self):
        detector=cv2.SIFT_create(nfeatures=256)
        matcher=cv2.BFMatcher(cv2.NORM_L2)
        a,b=[features(s.path,cv2,detector) for s in self.rows[:2]]
        raw=match_features(a,b,cv2,matcher)
        self.assertIsNotNone(raw)
        diag=match_support_regions(a,b,cv2,matcher,
            first_regions=[REGION],second_regions=[REGION])
        self.assertEqual(diag["statistics"],raw)
        self.assertGreater(diag["both_region_inliers"],0)
        self.assertEqual(diag["both_region_inliers"],raw["inliers"])
        self.assertEqual(diag["either_region_inliers"],raw["inliers"])
        no_region=match_support_regions(a,b,cv2,matcher)
        self.assertEqual(no_region["both_region_inliers"],0)
        self.assertEqual(no_region["statistics"],raw)
        ma=features(self.rows[0].path,cv2,detector,[REGION])
        mc=features(self.rows[2].path,cv2,detector,[REGION])
        real=match_support_regions(ma,mc,cv2,matcher,
            first_regions=[REGION],second_regions=[REGION])
        self.assertIsNotNone(real)
        self.assertEqual(real["either_region_inliers"],0)
        self.assertEqual(set(diag),{"statistics","first_region_inliers",
            "second_region_inliers","both_region_inliers","either_region_inliers"})
        with self.assertRaises(ValueError):
            match_support_regions(a,b,cv2,matcher,first_regions=[(0,0,1,1)])

    def test_cli_provenance_and_review(self):
        manifest=self.root/"manifest.csv"
        with manifest.open("w",newline="") as f:
            writer=csv.writer(f)
            writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
            writer.writerows([[r.path.name,r.label,r.split,r.group,r.sequence,*r.box] for r in self.rows])
        output=self.root/"scan"
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        args=[sys.executable,"-m","finder_audit","scan-geometry","--manifest",str(manifest),
              "--output",str(output),"--exclude-region",*map(str,REGION)]
        run=subprocess.run(args,cwd=repo,env=env,capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
        record=json.loads((output/"run.json").read_text())
        result=json.loads((output/"scan.json").read_text())
        self.assertEqual(record["config"]["exclude_regions"],[list(REGION)])
        self.assertEqual(result["near_duplicates"]["exclusion"]["rectangles"],[list(REGION)])
        self.assertGreater(summarize_review(output/"scan.json",output/"review.csv")["candidate_count"],0)
        bad=subprocess.run(args[:7]+[str(self.root/"bad"),"--exclude-region","0","nan","1","1"],
                           cwd=repo,env=env,capture_output=True,text=True)
        self.assertNotEqual(bad.returncode,0)
