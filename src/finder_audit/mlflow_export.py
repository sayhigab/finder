"""Export completed Finder classifier audits to a local MLflow SQLite store.

Only explicit aggregate metrics and integrity identifiers are exported. The
original run, images, class labels, group identifiers and artifacts are untouched.
"""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import uuid

from .provenance import stable_digest

_GROUPS = ("all_test", "declared_seen_groups", "declared_unseen_groups")
_VARIANTS = ("original", "foreground_masked", "background_masked", "random_background_masked")
_HASH = re.compile(r"[a-f0-9]{64}\Z")


def _digest(value, name):
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        raise ValueError(f"Invalid {name} SHA-256")
    return value


def _number(value, low, high, name):
    if type(value) not in (int, float) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"Invalid aggregate metric: {name}")
    return float(value)


def _metrics(result):
    metrics = {}
    sections = result["metrics"]
    for group in _GROUPS:
        section = sections.get(group)
        if section is None:
            if group == "all_test":
                raise ValueError("Missing all_test metrics")
            continue
        if "original" not in section:
            raise ValueError("Missing original metrics")
        for variant in _VARIANTS:
            if variant not in section:
                continue
            item = section[variant]
            prefix = f"{group}.{variant}."
            n = item["n"]
            if type(n) is not int or n <= 0:
                raise ValueError("Invalid aggregate sample count")
            metrics[prefix + "n"] = n
            for field, low, high in (
                ("accuracy", 0, 1), ("macro_f1", 0, 1),
                ("accuracy_drop_vs_paired_original", -1, 1), ("prediction_change_rate", 0, 1),
            ):
                metrics[prefix + field] = _number(item[field], low, high, field)
            fixed = item.get("fixed_true_class_score_drop")
            if fixed is not None:
                support = fixed["n"]
                if type(support) is not int or not 0 <= support <= n:
                    raise ValueError("Invalid fixed-score support")
                metrics[prefix + "fixed_score_n"] = support
                if support:
                    metrics[prefix + "fixed_score_mean_drop"] = _number(fixed["mean_drop"], -1, 1, "fixed score")
                elif fixed["mean_drop"] is not None:
                    raise ValueError("Zero-support fixed-score drop must be null")
    return metrics


def prepare_export(directory):
    directory = Path(directory)
    record = json.loads((directory / "run.json").read_text(encoding="utf-8"))
    if record.get("schema_version") != 1 or record.get("status") != "FINISHED":
        raise ValueError("Only FINISHED Finder v1 runs can be exported")
    source_id = str(uuid.UUID(record["run_id"]))
    config = record["config"]
    config_hash = _digest(record["config_sha256"], "config")
    if stable_digest(config) != config_hash:
        raise ValueError("Config integrity check failed")
    command = config.get("command")
    names = {"audit": ["custom_model"], "demo": ["raw_pixels", "foreground_control"]}.get(command)
    if names is None:
        raise ValueError("MLflow export supports classifier audit and demo runs only")
    artifact = record["artifacts"]["audit.json"]
    audit_hash = _digest(artifact["sha256"], "audit")
    report_bytes = (directory / "audit.json").read_bytes()
    if len(report_bytes) != artifact["size_bytes"] or hashlib.sha256(report_bytes).hexdigest() != audit_hash:
        raise ValueError("Audit integrity check failed")
    results = json.loads(report_bytes)
    if set(results) != set(names):
        raise ValueError("Unexpected classifier names in audit")
    tags = {"finder.run_id": source_id, "finder.audit_sha256": audit_hash,
            "finder.config_sha256": config_hash, "finder.command": command}
    for key in ("manifest_sha256", "model_artifact_sha256", "predictor_source_sha256"):
        if record.get(key) is not None:
            tags["finder." + key] = _digest(record[key], key)
    source = record.get("source", {})
    commit = source.get("commit")
    if commit is not None:
        if not isinstance(commit, str) or not re.fullmatch(r"([a-f0-9]{40}|[a-f0-9]{64})", commit):
            raise ValueError("Invalid source commit")
        tags["finder.git_commit"] = commit
    dirty = source.get("dirty")
    if type(dirty) is bool:
        tags["finder.git_dirty"] = str(dirty).lower()
    # Export only names Finder itself generates, not caller-provided tags or parameters.
    return [{ "model": name, "tags": {**tags, "finder.model": name},
              "metrics": _metrics(results[name])} for name in names]


def store_uri(directory):
    path = Path(directory).resolve()
    if any(char in str(path) for char in ("?", "#", "\n", "\r")):
        raise ValueError("Store path contains unsupported SQLite URI characters")
    return "sqlite:///" + (path / "finder.db").as_posix()


def export_mlflow(directory, store):
    directory, store = Path(directory).resolve(), Path(store).resolve()
    if store == directory or directory in store.parents:
        raise ValueError("MLflow store must be separate from the original audit directory")
    # Validate all models before performing any write.
    rows = prepare_export(directory)
    uri = store_uri(store)
    if (store / "finder.db").is_symlink():
        raise ValueError("MLflow database must not be a symlink")
    os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
    try:
        from mlflow.tracking import MlflowClient
    except ImportError as error:
        raise RuntimeError('Install MLflow export: pip install "finder-vision-audit[mlflow]"') from error
    store.mkdir(parents=True, exist_ok=True)
    client = MlflowClient(tracking_uri=uri)
    experiment = client.get_experiment_by_name("Finder audits")
    experiment_id = (experiment.experiment_id if experiment is not None else
                     client.create_experiment("Finder audits", artifact_location=(store / "artifacts").as_uri()))
    imported = []
    for item in rows:
        tags = item["tags"]
        # The query interpolates only UUID and fixed model names from prepare_export.
        existing = client.search_runs([experiment_id],
            f"tags.`finder.run_id` = '{tags['finder.run_id']}' AND tags.`finder.model` = '{item['model']}'")
        if existing:
            if (len(existing) != 1 or existing[0].info.status != "FINISHED"
                    or any(existing[0].data.tags.get(k) != v for k, v in tags.items())
                    or existing[0].data.metrics != item["metrics"]):
                raise ValueError("Conflicting or incomplete prior MLflow export; inspect the local store")
            imported.append(existing[0].info.run_id)
            continue
        run = client.create_run(experiment_id, tags=tags, run_name=f"finder-{tags['finder.run_id']}-{item['model']}")
        identifier = run.info.run_id
        try:
            for key, value in item["metrics"].items():
                client.log_metric(identifier, key, value, step=0)
            client.set_terminated(identifier, status="FINISHED")
        except Exception:
            client.set_terminated(identifier, status="FAILED")
            raise
        imported.append(identifier)
    return imported
