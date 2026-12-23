"""Exercise real model artifacts via the public CLI (optional backend dependencies)."""
import importlib.util
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from finder_audit.provenance import file_sha256

ROOT = Path(__file__).resolve().parents[1]


def has_dep(name):
    return importlib.util.find_spec(name) is not None


def fixture(folder):
    # Tiny controlled dataset, not a claim of model accuracy on wildlife.
    cfg = folder / "model.json"
    cfg.write_text(json.dumps({"labels": ["red", "blue"], "image_size": [4, 6],
                               "mean": [0, 0, 0], "std": [1, 1, 1], "output": "logits"}))
    rows = []
    for label, color in (("red", (255, 0, 0)), ("blue", (0, 0, 255))):
        path = folder / f"{label}.png"
        Image.new("RGB", (6, 4), color).save(path)
        rows.append([path.name, label, "test", label, "event", 0, 0, 2, 2])
    manifest = folder / "manifest.csv"
    with manifest.open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["image", "label", "split", "group", "sequence", "x0", "y0", "x1", "y1"])
        writer.writerows(rows)
    return manifest, cfg


def cli(*args, check=True):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join([str(ROOT / "src"), env.get("PYTHONPATH", "")])
    return subprocess.run([sys.executable, "-m", "finder_audit", *map(str, args)],
                          cwd=ROOT, env=env, check=check, capture_output=True, text=True)


class RuntimeTests(unittest.TestCase):
    def run_backend(self, folder, flag, path, backend):
        manifest, config = fixture(folder)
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
        import torch
        class RedBlue(torch.nn.Module):
            def forward(self, x):
                return x.mean(dim=(2, 3))[:, [0, 2]]
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            model = folder / "classifier.pt"
            torch.jit.trace(RedBlue().eval(), torch.zeros(1, 3, 4, 6)).save(str(model))
            self.run_backend(folder, "--torchscript-model", model, "torchscript")

    @unittest.skipUnless(has_dep("onnx") and has_dep("onnxruntime"), "ONNX runtime/test builder not installed")
    def test_onnx_cli_real_model(self):
        import onnx
        from onnx import TensorProto, helper
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            path = folder / "classifier.onnx"
            graph = helper.make_graph([
                helper.make_node("ReduceMean", ["image"], ["means"], axes=[2, 3], keepdims=0),
                helper.make_node("Gather", ["means", "indices"], ["logits"], axis=1)],
                "redblue", [helper.make_tensor_value_info("image", TensorProto.FLOAT, [1, 3, 4, 6])],
                [helper.make_tensor_value_info("logits", TensorProto.FLOAT, [1, 2])],
                initializer=[helper.make_tensor("indices", TensorProto.INT64, [2], [0, 2])])
            model = helper.make_model(graph, opset_imports=[helper.make_opsetid("", 13)], ir_version=8)
            onnx.checker.check_model(model)
            onnx.save(model, path)
            self.run_backend(folder, "--onnx-model", path, "onnx")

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
