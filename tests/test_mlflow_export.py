import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.mlflow_export import prepare_export, export_mlflow, store_uri, _metrics
from finder_audit.paired_control import matched_control
from finder_audit.event_support import event_diagnostics
from finder_audit.provenance import record_run


def sample_audit(root, command="audit", matched=False):
    metric = {"n": 2, "accuracy": 0.5, "macro_f1": 0.5,
              "accuracy_drop_vs_paired_original": 0, "prediction_change_rate": 0,
              "fixed_true_class_score_drop": {"n": 2, "mean_drop": 0.1}}
    name = "custom_model"
    audit = {name: {"metrics": {"all_test": {"original": metric},
                               "group:PRIVATE_CAMERA_X": {"original": metric},
                               "class:PRIVATE_SPECIES_Y": {"original": metric}},
                    "rows": [{"label": "PRIVATE_SPECIES_Y", "path": "/PRIVATE_FILE_Z.jpg"}]}}
    if matched:
        rows=[{"group":"PRIVATE_CAMERA_X","label":"a","predictions":{
            "original":{"label":"a"}, "foreground_masked":{"label":"b"},
            "random_background_masked":{"label":"a"}}},
              {"group":"PRIVATE_OTHER","label":"a","predictions":{
            "original":{"label":"a"}, "foreground_masked":{"label":"a"}}}]
        aggregate=matched_control(rows)
        audit[name]["matched_control"]={"all_test":aggregate,"group:PRIVATE_CAMERA_X":aggregate}
        event=event_diagnostics([(rows[0],"PRIVATE_EVENT"),(rows[1],"PRIVATE_EVENT_TWO")])
        audit[name]["event_support"]={"all_test":event,"group:PRIVATE_CAMERA_X":event}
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

    def test_matched_export_allowlist_and_support(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/"audit"
            sample_audit(root,matched=True)
            metrics=prepare_export(root)[0]["metrics"]
            prefix="all_test.matched_control."
            self.assertEqual(metrics[prefix+"n"],1)
            self.assertEqual(metrics[prefix+"total_n"],2)
            self.assertEqual(metrics[prefix+"accuracy_contrast"],1)
            self.assertEqual(metrics[prefix+"fixed_score_n"],0)
            self.assertNotIn(prefix+"fixed_score_contrast",metrics)
            self.assertNotIn(prefix+"bootstrap_low",metrics)
            self.assertNotIn("PRIVATE_",json.dumps(metrics))
            event="all_test.event.original_accuracy."
            self.assertEqual(metrics[event+"n_events"],2)
            self.assertEqual(metrics[event+"interval_available"],0)
            self.assertEqual(metrics["all_test.event.matched_control_contrast.equal_event_mean"],1)
            self.assertNotIn(event+"bootstrap_low",metrics)
            audit=json.loads((root/"audit.json").read_text())["custom_model"]
            audit["matched_control"]["all_test"]["n"]=3
            with self.assertRaisesRegex(ValueError,"Invalid matched-control support"):
                _metrics(audit)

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
            sample_audit(root,matched=True)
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
            self.assertEqual(runs[0].data.metrics["all_test.matched_control.accuracy_contrast"],1)
            self.assertEqual(runs[0].data.metrics["all_test.event.original_accuracy.n_events"],2)
