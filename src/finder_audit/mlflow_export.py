"""Export completed Finder classifier audits to a local MLflow SQLite store.

Only explicit aggregate metrics and integrity identifiers are exported. The
original run, images, class labels, group identifiers and artifacts are untouched.
"""
import math
import os
from pathlib import Path
import re
import uuid

from .provenance import load_completed_audit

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


def _matched_metrics(section, total, prefix):
    n = section["n"]
    if (type(n) is not int or type(section["total_n"]) is not int
            or section["total_n"] != total or not 0 <= n <= total
            or section["missing_control_n"] != total-n):
        raise ValueError("Invalid matched-control support")
    out = {prefix+"n": n, prefix+"total_n": total,
           prefix+"missing_control_n": total-n}
    for key, low, high in (("original_accuracy", 0, 1), ("foreground_accuracy", 0, 1),
                           ("control_accuracy", 0, 1), ("foreground_drop", -1, 1),
                           ("control_drop", -1, 1), ("accuracy_contrast", -1, 1)):
        if n:
            out[prefix+key] = _number(section[key], low, high, key)
        elif section[key] is not None:
            raise ValueError("Zero-support matched-control value must be null")
    score, cluster = section["fixed_true_class"], section["camera_cluster"]
    support, groups = score["n"], cluster["n_groups"]
    if type(support) is not int or not 0 <= support <= n:
        raise ValueError("Invalid matched-control score support")
    if type(groups) is not int or not (int(n>0) <= groups <= n):
        raise ValueError("Invalid matched-control group support")
    out[prefix+"fixed_score_n"] = support
    out[prefix+"n_groups"] = groups
    for key in ("foreground_drop", "control_drop", "contrast"):
        if support:
            out[prefix+"fixed_score_"+key] = _number(score[key], -1, 1, key)
        elif score[key] is not None:
            raise ValueError("Zero-support matched score must be null")
    if groups:
        out[prefix+"equal_camera_contrast"] = _number(cluster["equal_camera_contrast"], -1, 1, "camera contrast")
    elif cluster["equal_camera_contrast"] is not None:
        raise ValueError("Zero-group camera contrast must be null")
    interval = cluster["bootstrap_95"]
    if interval is not None:
        if groups < 5 or not isinstance(interval, list) or len(interval) != 2:
            raise ValueError("Invalid matched-control bootstrap interval")
        lo, hi = (_number(v, -1, 1, "matched interval") for v in interval)
        if lo > hi:
            raise ValueError("Invalid matched-control interval order")
        out[prefix+"bootstrap_low"] = lo
        out[prefix+"bootstrap_high"] = hi
    return out


def _event_metrics(item, expected_n, prefix, *, low):
    n, events, groups = (item[k] for k in ("n_images", "n_events", "n_groups"))
    if (any(type(v) is not int for v in (n, events, groups))
            or n != expected_n or not 0 <= groups <= events <= n
            or (n > 0 and not groups)):
        raise ValueError("Invalid capture-event support")
    out = {prefix+"n_images": n, prefix+"n_events": events, prefix+"n_groups": groups}
    for key, maximum in (("multi_image_events", events), ("mixed_label_events", events),
                         ("max_images_per_event", n), ("single_event_groups", groups)):
        value = item[key]
        if type(value) is not int or not 0 <= value <= maximum:
            raise ValueError("Invalid capture-event count")
        if key == "max_images_per_event" and n and value < 1:
            raise ValueError("Invalid largest capture-event support")
        out[prefix+key] = value
    for key in ("equal_event_mean", "equal_camera_event_mean"):
        if n:
            out[prefix+key] = _number(item[key], low, 1, key)
        elif item[key] is not None:
            raise ValueError("Zero-support event mean must be null")
    interval = item["hierarchical_bootstrap_95"]
    out[prefix+"interval_available"] = int(interval is not None)
    if interval is not None:
        if groups < 5 or not isinstance(interval, list) or len(interval) != 2:
            raise ValueError("Invalid hierarchical interval")
        lo, hi = (_number(x, low, 1, "hierarchical interval") for x in interval)
        if lo > hi:
            raise ValueError("Invalid hierarchical interval order")
        out[prefix+"bootstrap_low"] = lo
        out[prefix+"bootstrap_high"] = hi
    return out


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
        matched = result.get("matched_control", {}).get(group)
        if matched is not None:
            metrics.update(_matched_metrics(matched, section["original"]["n"], group+".matched_control."))
        event = result.get("event_support", {}).get(group)
        if event is not None:
            if matched is None:
                raise ValueError("Event diagnostics require matched-control support")
            metrics.update(_event_metrics(event["original_accuracy"], section["original"]["n"],
                                          group+".event.original_accuracy.", low=0))
            metrics.update(_event_metrics(event["matched_control_contrast"], matched["n"],
                                          group+".event.matched_control_contrast.", low=-1))
    return metrics


def prepare_export(directory):
    record, results = load_completed_audit(directory)
    source_id = str(uuid.UUID(record["run_id"]))
    config_hash = _digest(record["config_sha256"], "config")
    command = record["config"]["command"]
    names = {"audit": ["custom_model"], "demo": ["raw_pixels", "foreground_control"]}[command]
    audit_hash = _digest(record["artifacts"]["audit.json"]["sha256"], "audit")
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
