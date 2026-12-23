import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.mlflow_export import prepare_export, export_mlflow, store_uri
from finder_audit.provenance import record_run


def sample_audit(root, command="audit"):
    metric = {"n": 2, "accuracy": 0.5, "macro_f1": 0.5,
              "accuracy_drop_vs_paired_original": 0, "prediction_change_rate": 0,
              "fixed_true_class_score_drop": {"n": 2, "mean_drop": 0.1}}
    name = "custom_model"
    audit = {name: {"metrics": {"all_test": {"original": metric},
                               "group:PRIVATE_CAMERA_X": {"original": metric},
                               "class:PRIVATE_SPECIES_Y": {"original": metric}},
                    "rows": [{"label": "PRIVATE_SPECIES_Y", "path": "/PRIVATE_FILE_Z.jpg"}]}}
    with record_run(root, {"command": command, "seed": 42, "private_unrecognized": "PRIVATE_CONFIG_Z"}):
        (root / "audit.json").write_text(json.dumps(audit), encoding="utf-8")


class ExportTests(unittest.TestCase):
    def test_only_allowlisted_aggregate_metrics(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "audit"
            sample_audit(root)
            results = prepare_export(root)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["metrics"]["all_test.original.accuracy"], 0.5)
            self.assertEqual(results[0]["metrics"]["all_test.original.fixed_score_n"], 2)
            self.assertNotIn("PRIVATE_", json.dumps(results))

    def test_rejects_tampered_data_and_unfinished_runs(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "audit"
            sample_audit(root)
            with (root / "audit.json").open("a") as f:
                f.write(" ")
            with self.assertRaisesRegex(ValueError, "integrity"):
                prepare_export(root)
            run = json.loads((root / "run.json").read_text())
            run["status"] = "RUNNING"
            (root / "run.json").write_text(json.dumps(run))
            with self.assertRaisesRegex(ValueError, "FINISHED"):
                prepare_export(root)

    def test_refuses_storing_inside_source(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "audit"
            sample_audit(root)
            with self.assertRaisesRegex(ValueError, "separate"):
                export_mlflow(root, root / "store")

    @unittest.skipUnless(importlib.util.find_spec("mlflow"), "optional MLflow dependency not installed")
    def test_real_local_sqlite_export_and_idempotent_retry(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / "audit"
            store = Path(d) / "local-store"
            sample_audit(root)
            # Explicit SQLite URI must override any configured remote tracking URI.
            with patch.dict("os.environ", {"MLFLOW_TRACKING_URI": "http://127.0.0.1:1"}):
                first = export_mlflow(root, store)
                second = export_mlflow(root, store)
            self.assertEqual(first, second)
            self.assertTrue((store / "finder.db").is_file())
            self.assertNotIn(b"PRIVATE_", (store / "finder.db").read_bytes())
            from mlflow.tracking import MlflowClient
            client = MlflowClient(tracking_uri=store_uri(store))
            experiment = client.get_experiment_by_name("Finder audits")
            runs = client.search_runs([experiment.experiment_id])
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0].info.status, "FINISHED")
            self.assertEqual(runs[0].data.metrics["all_test.original.accuracy"], 0.5)
