import subprocess
import sys
import tempfile
import os
import json
from pathlib import Path
import unittest

class DocumentedDemoTest(unittest.TestCase):
    def test_runnable_example(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            demo=Path(d)/"demo"
            audit=Path(d)/"audit"
            env={**os.environ,"PYTHONPATH":os.pathsep.join((str(root/"src"),str(root)))}
            subprocess.run([sys.executable,"-m","finder_audit","demo","--output",str(demo)],
                           cwd=root,env=env,check=True,capture_output=True)
            subprocess.run([sys.executable,"-m","finder_audit","audit","--manifest",str(demo/"synthetic/manifest.csv"),
                           "--predictor","examples.demo_adapter:predict","--output",str(audit)],
                           cwd=root,env=env,check=True,capture_output=True)
            result=json.loads((audit/"audit.json").read_text())["custom_model"]
            self.assertEqual(result["n_test"],160)
            self.assertEqual(result["metrics"]["all_test"]["original"]["accuracy"],1.0)
            self.assertTrue((audit/"report.html").is_file())
