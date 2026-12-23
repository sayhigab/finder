"""Exercise real model artifacts via the public CLI (optional backend dependencies)."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit.provenance import file_sha256

ROOT = Path(__file__).resolve().parents[1]


def has_dep(name):
    return importlib.util.find_spec(name) is not None


def fixture(folder):
    from examples.local_model_demo import write_fixture
    return write_fixture(folder)


def cli(*args, check=True):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    return subprocess.run([sys.executable, "-m", "finder_audit", *map(str, args)],
                          cwd=ROOT, env=env, check=check, capture_output=True, text=True)


class RuntimeTests(unittest.TestCase):
    def run_backend(self, folder, flag, path, backend):
        manifest, config = folder / "manifest.csv", folder / "model.json"
        output = folder / "run"
        cli("audit", "--manifest", manifest, flag, path, "--model-config", config, "--output", output)
        result = json.loads((output / "audit.json").read_text())["custom_model"]
        self.assertEqual(result["n_test"], 2)
        self.assertEqual(result["metrics"]["all_test"]["original"]["accuracy"], 1.0)
        self.assertEqual(result["metrics"]["all_test"]["foreground_masked"]["fixed_true_class_score_drop"]["n"], 2)
        self.assertGreater(result["metrics"]["all_test"]["foreground_masked"]["fixed_true_class_score_drop"]["mean_drop"], 0)
        record = json.loads((output / "run.json").read_text())
        self.assertEqual(record["status"], "FINISHED")
        self.assertEqual(record["model_artifact_sha256"], file_sha256(path))
        self.assertEqual(record["config"]["model_config_sha256"], file_sha256(config))
        self.assertEqual(record["config"]["predictor_backend"], backend)
        self.assertTrue(record["predictor_source_sha256"])
        self.assertNotIn(str(folder), (output / "run.json").read_text())
        self.assertTrue((output / "report.html").is_file())

    @unittest.skipUnless(has_dep("torch"), "torch extra not installed")
    def test_torchscript_cli_real_model(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "fixture"
            subprocess.run([sys.executable, "examples/local_model_demo.py",
                            "--backend", "torchscript", "--output", str(folder)],
                           cwd=ROOT, check=True, capture_output=True)
            self.run_backend(folder, "--torchscript-model", folder/"classifier.pt", "torchscript")

    @unittest.skipUnless(has_dep("onnx") and has_dep("onnxruntime"), "ONNX runtime/test builder not installed")
    def test_onnx_cli_real_model(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d) / "fixture"
            subprocess.run([sys.executable, "examples/local_model_demo.py",
                            "--backend", "onnx", "--output", str(folder)],
                           cwd=ROOT, check=True, capture_output=True)
            self.run_backend(folder, "--onnx-model", folder/"classifier.onnx", "onnx")

    def test_cli_rejects_missing_config_and_conflicting_backends(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            manifest, cfg = fixture(folder)
            common = ("audit", "--manifest", manifest, "--output", folder/"out")
            result = cli(*common, "--onnx-model", folder/"missing.onnx", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("require --model-config", result.stderr)
            result = cli(*common, "--torchscript-model", folder/"missing.pt", "--predictor", "x:y", check=False)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((folder/"out").exists())
