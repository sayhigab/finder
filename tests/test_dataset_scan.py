import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image

class DatasetScanTests(unittest.TestCase):
    def test_scan_cli_without_model(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            Image.new("RGB",(20,20),"gray").save(p/"a.png")
            Image.new("RGB",(40,40),"gray").save(p/"b.png")
            (p/"manifest.csv").write_text("image,label,split,group,sequence,x0,y0,x1,y1\na.png,a,train,g1,s1,0,0,10,10\nb.png,a,test,g2,s2,0,0,20,20\n")
            root=Path(__file__).resolve().parents[1]
            env={**os.environ,"PYTHONPATH":str(root/"src")}
            subprocess.run([sys.executable,"-m","finder_audit","scan","--manifest",str(p/"manifest.csv"),
                            "--output",str(p/"out"),"--near-rank-secondary"],cwd=root,env=env,check=True,capture_output=True)
            raw=(p/"out/scan.json").read_text()
            self.assertNotIn(str(p),raw)
            result=json.loads(raw)
            self.assertEqual(result["near_duplicates"]["candidate_count"],1)
            self.assertEqual(result["near_duplicates"]["candidates"][0]["secondary_hamming_distance"],0)
            with (p/"out/review.csv").open() as f: review=list(csv.DictReader(f))
            self.assertEqual(review[0]["decision"],"")
            self.assertEqual(review[0]["notes"],"")
            self.assertEqual(review[0]["first_sample"],"1")
