"""Aggregate reconciliation of two private blinded morphology reader JSONL files.

Structural checks and descriptive agreement do not establish expert diagnosis,
biological correctness, independence of readers, or species accuracy.
"""
from collections import Counter
import json
from pathlib import Path
import re

ID_FIELD = "id"
ID_FORMAT = re.compile(r"[0-9a-f]{16}\Z")
VISIBILITY = ("O", "N", "I")
VISIBILITY_FIELDS = ("whole_lateral", "head_profile", "flank_pattern", "peduncle_plates",
                     "caudal_shape", "dorsal_pigment", "anal_pigment")
STATE_FIELDS = {
    "rostrum_state": ("head_profile", ("none_visible", "short_rounded", "short_pointed",
                                        "long_pointed", "bulbous", "indeterminate")),
    "caudal_state": ("caudal_shape", ("forked", "lunate", "truncate", "rounded",
                                       "other", "indeterminate")),
}
REQUIRED = {ID_FIELD, *VISIBILITY_FIELDS, *STATE_FIELDS}


def _unique_object(pairs):
    output = {}
    for key, value in pairs:
        if key in output:
            raise ValueError("Duplicate field in reader object")
        output[key] = value
    return output


def _invalid_constant(value):
    raise ValueError("Nonstandard JSON constant")


def _load_reader(path, reader):
    rows = {}
    try:
        with Path(path).open(encoding="utf-8-sig") as stream:
            for line in stream:
                if not line.strip():
                    raise ValueError("Blank JSONL line")
                try:
                    row = json.loads(line, object_pairs_hook=_unique_object,
                                     parse_constant=_invalid_constant)
                except (ValueError, RecursionError):
                    raise ValueError("Invalid JSONL object") from None
                if not isinstance(row, dict) or not REQUIRED.issubset(row):
                    raise ValueError("Missing required reader fields or non-object record")
                token = row[ID_FIELD]
                if not isinstance(token, str) or not ID_FORMAT.fullmatch(token):
                    raise ValueError("Invalid blind ID format")
                if token in rows:
                    raise ValueError("Duplicate blind ID")
                for field in VISIBILITY_FIELDS:
                    if row[field] not in VISIBILITY:
                        raise ValueError("Invalid visibility value for " + field)
                for field, (_, states) in STATE_FIELDS.items():
                    if row[field] not in states:
                        raise ValueError("Invalid categorical value for " + field)
                # Accept arbitrary literal extra text fields without interpreting them,
                # copying their names/values, or allowing nested metadata to enter output.
                if any(not isinstance(row[key], str) for key in row.keys() - REQUIRED):
                    raise ValueError("Extra reader fields must be literal text")
                rows[token] = {field: row[field] for field in (*VISIBILITY_FIELDS, *STATE_FIELDS)}
    except UnicodeError:
        raise ValueError("Invalid reader text encoding") from None
    except ValueError as error:
        # Every upstream exception uses a fixed message, no raw values or paths.
        raise ValueError(f"Reader {reader}: {error}") from None
    if not rows:
        raise ValueError(f"Reader {reader}: empty reader file")
    return rows


def _matrix(pairs, values):
    counter = Counter(pairs)
    return {a: {b: counter[a, b] for b in values} for a in values}


def _counts(pairs, values, position):
    counter = Counter(pair[position] for pair in pairs)
    return {value: counter[value] for value in values}


def _visibility_summary(paired):
    agreement = sum(a == b for a, b in paired)
    return {"paired": len(paired),
            "reader_a_counts": _counts(paired, VISIBILITY, 0),
            "reader_b_counts": _counts(paired, VISIBILITY, 1),
            "paired_counts_a_by_b": _matrix(paired, VISIBILITY),
            "both_observable": sum(a == b == "O" for a, b in paired),
            "exact_agreement": agreement,
            "disagreement": len(paired) - agreement}


def _state_summary(a, b, ids, state_field, visibility_field, states):
    # A determinate category with corresponding N/I is inconsistent, not evidence.
    # Keep it as a count for re-review, never use it in categorical agreement.
    declared, both_o, determinate = [], [], []
    inconsistent = {"reader_a": 0, "reader_b": 0}
    for token in ids:
        row_a, row_b = a[token], b[token]
        va, vb = row_a[visibility_field], row_b[visibility_field]
        sa, sb = row_a[state_field], row_b[state_field]
        declared.append((sa, sb))
        inconsistent["reader_a"] += va != "O" and sa != "indeterminate"
        inconsistent["reader_b"] += vb != "O" and sb != "indeterminate"
        if va == vb == "O":
            both_o.append((sa, sb))
            if sa != "indeterminate" and sb != "indeterminate":
                determinate.append((sa, sb))
    determinate_values = tuple(state for state in states if state != "indeterminate")
    agree = sum(a_state == b_state for a_state, b_state in determinate)
    literal_agree = sum(a_state == b_state for a_state, b_state in both_o)
    return {
        "visibility_field": visibility_field,
        "paired": len(ids),
        "reader_a_declared_state_counts": _counts(declared, states, 0),
        "reader_b_declared_state_counts": _counts(declared, states, 1),
        "both_observable": len(both_o),
        "not_jointly_observable": len(ids) - len(both_o),
        "both_observable_state_reader_a_counts": _counts(both_o, states, 0),
        "both_observable_state_reader_b_counts": _counts(both_o, states, 1),
        "both_observable_state_pairs_a_by_b": _matrix(both_o, states),
        "both_observable_literal_agreement": literal_agree,
        "both_observable_literal_disagreement": len(both_o) - literal_agree,
        "both_observable_at_least_one_indeterminate": len(both_o) - len(determinate),
        "both_observable_both_indeterminate": sum(x == y == "indeterminate" for x, y in both_o),
        "both_observable_both_determinate": len(determinate),
        "determinate_state_pairs_a_by_b": _matrix(determinate, determinate_values),
        "determinate_exact_agreement": agree,
        "determinate_disagreement": len(determinate) - agree,
        "nonobservable_with_determinate_state": inconsistent,
    }


def reconcile_naso_readers(reader_a, reader_b):
    """Check paired declarations, then return only fixed-schema aggregate counts."""
    # Distinct files necessary, not proof of reader independence.
    if Path(reader_a).samefile(reader_b):
        raise ValueError("Reader files must be distinct")
    a = _load_reader(reader_a, "A")
    b = _load_reader(reader_b, "B")
    if a.keys() != b.keys():
        raise ValueError("Reader files must contain identical unique blind ID sets")
    ids = tuple(sorted(a))
    return {
        "schema_version": 1,
        "paired_records": len(ids),
        "visibility": {
            field: _visibility_summary([(a[token][field], b[token][field]) for token in ids])
            for field in VISIBILITY_FIELDS
        },
        "categorical_states": {
            field: _state_summary(a, b, ids, field, visibility, states)
            for field, (visibility, states) in STATE_FIELDS.items()
        },
        "scientific_accuracy_measured": False,
        "expert_diagnosis_validated": False,
        "reader_independence_verified": False,
        "limitations": [
            "Visibility agreement includes O/O, N/N and I/I; it is not taxonomic accuracy.",
            "Substantive categorical agreement requires both readers to report O and determinate states.",
            "Literal agreement includes both indeterminate states; those are not substantive morphology agreement.",
            "Indeterminate and nonobservable records are not evidence of absence or agreement on morphology.",
            "A correctly formatted blind ID does not prove randomness, specimen identity or independent sampling.",
            "The command ignores extra text, does not examine photos or source metadata, and does not resolve differences.",
        ],
    }
