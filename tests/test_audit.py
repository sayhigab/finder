import csv
import tempfile
import unittest
from pathlib import Path
import numpy as np
from PIL import Image
from finder_audit.core import Sample,audit,leakage,load_manifest,metrics,variants,camera_accuracy
from finder_audit.demo import benchmark

class AuditTests(unittest.TestCase):
    def test_mask_geometry_and_control(self):
        im=Image.new("RGB",(20,20),(10,20,30))
        result=variants(im,(4,4,8,8),3)
        a=np.array(result["foreground_masked"])
        b=np.array(result["random_background_masked"])
        self.assertEqual(int(np.sum(np.all(a==127,axis=2))),16)
        self.assertEqual(int(np.sum(np.all(b==127,axis=2))),16)
        self.assertTrue(np.all(b[4:8,4:8]==[10,20,30]))
        self.assertEqual(int(np.sum(np.all(np.array(result["background_masked"])==127,axis=2))),384)
        self.assertTrue(np.array_equal(b,np.array(variants(im,(4,4,8,8),3)["random_background_masked"])))
        self.assertNotIn("random_background_masked",variants(im,(0,0,20,20)))

    def fixture(self,folder):
        p=Path(folder)
        Image.new("RGB",(10,10),"red").save(p/"a.png")
        Image.new("RGB",(10,10),"red").save(p/"b.png")
        return [Sample(p/"a.png","deer","train","cam","seq",(0,0,2,2)),
                Sample(p/"b.png","deer","test","cam","seq",(0,0,2,2))]

    def test_exact_pixel_and_metadata_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            rows=self.fixture(d)
            self.assertEqual({k:len(v) for k,v in leakage(rows).items()},
                             {"group":1,"sequence":1,"pixels":1})

    def test_no_training_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            rows=self.fixture(d)[1:]
            r=audit(rows,lambda im:("deer",1))
            self.assertFalse(r["train_metadata_available"])
            self.assertNotIn("declared_unseen_groups",r["metrics"])
            self.assertEqual(r["metrics"]["all_test"]["original"]["accuracy"],1)

    def test_paired_control_missing(self):
        with tempfile.TemporaryDirectory() as d:
            rows=self.fixture(d)[1:]
            s=rows[0]
            rows.append(Sample(s.path,"deer","test","cam2","seq2",(0,0,10,10)))
            r=audit(rows,lambda im:("deer",1))
            self.assertEqual(r["metrics"]["all_test"]["random_background_masked"]["n"],1)
            self.assertEqual(r["matched_control"]["all_test"]["n"],1)
            self.assertEqual(r["matched_control"]["all_test"]["missing_control_n"],1)
            self.assertEqual(r["matched_control"]["group:cam2"]["n"],0)

    def test_manifest_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            self.fixture(p)
            manifest=p/"manifest.csv"
            with manifest.open("w",newline="") as f:
                w=csv.writer(f)
                w.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
                w.writerow(["a.png","deer","test","cam","event",0,0,11,2])
            with self.assertRaisesRegex(ValueError,"Invalid bounding box"):
                load_manifest(manifest)

    def test_manifest_rejects_traversal(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            manifest=p/"manifest.csv"
            manifest.write_text("image,label,split,group,sequence,x0,y0,x1,y1\n../a.png,deer,test,cam,event,0,0,2,2\n")
            with self.assertRaisesRegex(ValueError,"escapes"):
                load_manifest(manifest)

    def test_invalid_predictor(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"invalid label or confidence"):
                audit(self.fixture(d),lambda im:("deer",float("nan")))

    def test_macro_f1(self):
        m=metrics([("a","a"),("a","b"),("b","b"),("b","b")])
        self.assertEqual(m["accuracy"],.75)
        self.assertAlmostEqual(m["macro_f1"],(2/3+4/5)/2)
        lo,hi=m["wilson_95_descriptive"]
        self.assertLessEqual(lo,.75)
        self.assertGreaterEqual(hi,.75)

    def test_camera_weights_and_small_cluster_guard(self):
        def make(group, correct):
            return {"group":group,"label":"a","predictions":{"original":{"label":"a" if correct else "b"}}}
        rows=[make("big",True) for _ in range(100)]+[make("small",False)]
        r=camera_accuracy(rows,"original",42)
        self.assertEqual(r["equal_camera_accuracy"],.5)
        self.assertEqual(r["n_groups"],2)
        self.assertIsNone(r["bootstrap_95"])
        rows=[make(str(i),i%2==0) for i in range(6)]
        r=camera_accuracy(rows,"original",42)
        self.assertEqual(r,camera_accuracy(rows,"original",42))
        self.assertIsNotNone(r["bootstrap_95"])

    def test_controlled_shortcut(self):
        with tempfile.TemporaryDirectory() as d:
            r=benchmark(Path(d)/"dataset",seed=42)
            bad=r["raw_pixels"]["metrics"]
            good=r["foreground_control"]["metrics"]
            self.assertGreaterEqual(bad["declared_seen_groups"]["original"]["accuracy"],.95)
            self.assertLessEqual(bad["declared_unseen_groups"]["original"]["accuracy"],.1)
            self.assertGreaterEqual(good["declared_unseen_groups"]["original"]["accuracy"],.95)
            self.assertGreaterEqual(good["declared_unseen_groups"]["background_masked"]["accuracy"],.95)
            self.assertLessEqual(good["declared_unseen_groups"]["foreground_masked"]["accuracy"],.6)
            self.assertEqual(len(r["raw_pixels"]["split_leakage"]["group"]),2)

if __name__=="__main__": unittest.main()
