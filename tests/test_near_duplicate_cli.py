import csv
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

class NearDuplicateCLITests(unittest.TestCase):
    def test_real_cli_reports_candidates(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            Image.new("RGB",(20,20),"gray").save(p/"train.png")
            Image.new("RGB",(40,40),"gray").save(p/"test.png")
            with (p/"manifest.csv").open("w",newline="") as f:
                writer=csv.writer(f)
                writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
                writer.writerow(["train.png","a","train","cam1","event1",0,0,10,10])
                writer.writerow(["test.png","a","test","cam2","event2",0,0,20,20])
            (p/"test_adapter.py").write_text('def predict(image):\n    return "a", 1.0\n')
            src=str(Path(__file__).resolve().parents[1]/"src")
            env=dict(os.environ,PYTHONPATH=os.pathsep.join((str(p),src)))
            cmd=[sys.executable,"-m","finder_audit","audit","--manifest",str(p/"manifest.csv"),
                 "--predictor","test_adapter:predict","--output",str(p/"out"),"--near-duplicates"]
            subprocess.run(cmd,cwd=p,env=env,check=True,capture_output=True,text=True)
            result=json.loads((p/"out/audit.json").read_text())["custom_model"]
            self.assertEqual(result["near_duplicates"]["candidate_count"],1)
            self.assertTrue(result["near_duplicates"]["search_complete"])
            report=(p/"out/report.html").read_text()
            self.assertIn("Perceptual candidates: 1",report)
            self.assertNotIn(str(p),report)

if __name__=="__main__": unittest.main()
