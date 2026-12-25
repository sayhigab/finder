"""Compare two declared event-level predictions on exactly one fixed test set."""
import csv
import hashlib
from io import StringIO
from pathlib import Path

from .event_temporal import _text
from .paired_event_accuracy import paired_event_accuracy

MAX_BYTES = 64 * 1024**2
MAX_EVENTS = 100_000
MAX_STRATA = 1_000
METADATA_FIELDS = ("event_id", "stratum", "label")
PREDICTION_FIELDS = ("event_id", "prediction")


def _read(path, fields):
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Paired event input exceeds 64 MiB")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != list(fields):
        raise ValueError("Paired event input requires exact documented columns")
    values = {}
    for index, row in enumerate(reader, 1):
        if index > MAX_EVENTS:
            raise ValueError("Paired event input exceeds 100,000 events")
        if None in row or any(not _text(v) for v in row.values()):
            raise ValueError("Malformed paired event input row")
        event = row["event_id"]
        if event in values:
            raise ValueError("Duplicate paired event ID")
        values[event] = tuple(row[key] for key in fields[1:])
    if not values:
        raise ValueError("No declared paired event records")
    return values, hashlib.sha256(raw).hexdigest()


def audit_paired_event_predictions(metadata_path, first_path, second_path, *, class_support=False):
    metadata, metadata_sha = _read(metadata_path, METADATA_FIELDS)
    first, first_sha = _read(first_path, PREDICTION_FIELDS)
    second, second_sha = _read(second_path, PREDICTION_FIELDS)
    if first.keys() != metadata.keys() or second.keys() != metadata.keys():
        raise ValueError("Both prediction files must cover exactly the declared test event IDs")
    if len({stratum for stratum, _ in metadata.values()}) > MAX_STRATA:
        raise ValueError("Paired event report exceeds 1,000 declared strata")
    result = paired_event_accuracy(
        (event, stratum, label, first[event][0], second[event][0])
        for event, (stratum, label) in metadata.items())
    report = {
        "schema_version": 1,
        "dataset_format": "Paired event predictions",
        "scope": "fixed_declared_test_events_two_prediction_files",
        "source_sha256": {"metadata": metadata_sha, "first": first_sha, "second": second_sha},
        "paired_test": result,
        "limitations": "Supplied event-level labels and predictions only; no inference, training, "
                       "reassignment or filtering. Equal-stratum weighting is descriptive, "
                       "not evidence of independence, causality, leakage or statistical significance.",
    }
    if class_support:
        from .paired_class_support import paired_class_support
        report["class_support"] = paired_class_support(
            (label, first[event][0], second[event][0])
            for event, (_, label) in metadata.items())
    return report
