"""Offline manual observation/literature value comparison; never identification."""
import argparse
import json
import math
from pathlib import Path

from . import taxonomic_context as context
from .taxonomic_reconcile import HEX64, _load


SCHEMA = "finder-taxonomic-documentary-comparison-v1"
REQUEST_SCHEMA = "finder-taxonomic-manual-observation-v1"
MAX_REQUEST = 16 * 1024
MAX_TEXT = 1000
STATES = ("observed", "confirmed_absent", "not_observable", "indeterminate")
CURRENT_EVIDENCE = frozenset((
    "institutional_secondary", "observed_sample", "published_diagnostic",
    "descriptive_observation", "cited_sample", "morphological_description",
    "primary_taxonomic_description", "primary_morphological_study", "taxonomic_revision",
))
DENOMINATORS = {"percent_SL": "SL", "percent_HL": "HL", "percent_TL": "TL"}
COUNT_UNITS = frozenset(("count", "scale_rows"))
NUMERIC_UNITS = COUNT_UNITS | frozenset(DENOMINATORS) | {"mm", "ratio"}


class ComparisonError(ValueError):
    """Path-free rejection of an invalid documentary request."""


def _need(condition, message):
    if not condition:
        raise ComparisonError(message)


def _text(value, bound=MAX_TEXT):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= bound


def _optional_text(value):
    return value is None or _text(value)


def _number(value, unit):
    return (type(value) in (int, float) and 0 <= value <= 10**12
            and math.isfinite(value)
            and (unit != "count" or type(value) is int)
            and (unit != "scale_rows" or float(value * 2).is_integer()))


def _request(obs):
    fields = ("schema", "accepted_aphia_id", "character_id", "unit", "modality",
              "state", "value", "examination_confirmed", "measurement_method",
              "denominator", "conditions")
    _need(isinstance(obs, dict) and set(obs) == set(fields),
          "Invalid manual observation fields")
    _need(obs["schema"] == REQUEST_SCHEMA and context._id(obs["accepted_aphia_id"])
          and _text(obs["character_id"], 160) and _text(obs["unit"], 80)
          and obs["modality"] in context.OBSERVATIONS and obs["state"] in STATES
          and type(obs["examination_confirmed"]) is bool
          and all(_optional_text(obs[k]) for k in ("measurement_method", "denominator", "conditions")),
          "Invalid manual observation")
    state, value = obs["state"], obs["value"]
    if state == "observed":
        _need(obs["examination_confirmed"]
              and (_text(value) if obs["unit"] == "categorical" else _number(value, obs["unit"])),
              "An observed value requires explicit examination and literal/numeric value")
    else:
        _need(value is None, "Non-value states cannot provide a measured or literal value")
        if state == "confirmed_absent":
            _need(obs["examination_confirmed"], "Absence must be explicitly examined")
    return dict(obs)


def _comparison(obs, fact):
    """Literal/numeric relation only, never a judgment of taxonomic support."""
    def result(relation, reason):
        return {"relation": relation, "reason": reason,
                "method_equivalence_verified": False, "subject_identity_verified": False,
                "source_scope_equivalence_verified": False}
    def nc(reason):
        return result("not_comparable", reason)

    if fact["unit"] != obs["unit"]:
        return nc("different_exact_unit")
    if obs["state"] != "observed":
        # Even confirmed absence has no literal or measured value; the
        # documentary corpus does not encode a canonical absence state.
        return nc("no_observed_value_" + obs["state"])
    unit, value, operator = obs["unit"], obs["value"], fact["operator"]
    if unit == "categorical":
        if obs["denominator"] is not None or fact.get("denominator") is not None:
            return nc("unexpected_categorical_denominator")
        if operator != "equals" or not _text(fact.get("value")):
            return nc("unsupported_categorical_operator_or_value")
        matched = value == fact["value"]
        reason = "literal_equality_only"
    else:
        if unit not in NUMERIC_UNITS:
            return nc("unsupported_numeric_unit")
        if obs["measurement_method"] is None:
            return nc("measurement_method_not_declared")
        if "measurement_method" in fact and fact["measurement_method"] != obs["measurement_method"]:
            return nc("different_explicit_measurement_method")
        if unit in DENOMINATORS:
            if obs["denominator"] != DENOMINATORS[unit]:
                return nc("percentage_denominator_not_exact")
            if "denominator" in fact and fact["denominator"] != obs["denominator"]:
                return nc("different_explicit_source_denominator")
        elif unit == "ratio":
            # Do not parse prose, character IDs or reciprocal ratios into a
            # denominator. Require a future structured source declaration.
            if not _text(fact.get("denominator")) or not _text(obs["denominator"]):
                return nc("ratio_denominator_not_explicit_on_both_sides")
            if fact["denominator"] != obs["denominator"]:
                return nc("different_explicit_source_denominator")
        elif obs["denominator"] is not None or fact.get("denominator") is not None:
            return nc("unexpected_numeric_denominator")
        if operator == "interval":
            low, high = fact.get("min"), fact.get("max")
            if not (_number(low, unit) and _number(high, unit) and low <= high):
                return nc("invalid_documentary_numeric_interval")
            matched = low <= value <= high
        elif operator in ("equals", "gte", "lt"):
            bound = fact.get("value")
            if not _number(bound, unit):
                return nc("invalid_documentary_numeric_value")
            matched = (value == bound if operator == "equals" else
                       value >= bound if operator == "gte" else value < bound)
        else:
            return nc("unsupported_numeric_operator")
        reason = "verbatim_numeric_operator_only"
    return result("within_documented_value" if matched else "outside_documented_value", reason)


def compare(knowledge, species_ledger, ledger_sha256, corpus_sha256, observation,
            *, limit=50, offset=0):
    """Compare a declared observation only to exact, pinned current facts."""
    obs = _request(observation)
    _need(isinstance(corpus_sha256, str) and HEX64.fullmatch(corpus_sha256),
          "Exact corpus SHA-256 required")
    page = context.query(knowledge, species_ledger, ledger_sha256, obs["accepted_aphia_id"],
                         character_id=obs["character_id"], modality=obs["modality"],
                         limit=limit, offset=offset)
    _need(page["corpus"]["ordered_names_and_bytes_sha256"] == corpus_sha256,
          "Corpus digest does not match independent pin")
    records, excluded = [], 0
    for record in page["records"]:
        fact = record["fact"]
        if (fact.get("inference_eligible") is False
                or fact.get("status") != "literature_not_model_validated"
                or fact.get("evidence_kind") not in CURRENT_EVIDENCE):
            excluded += 1
            continue
        _need(fact["character_id"] == obs["character_id"]
              and fact["observation"] == obs["modality"], "Context exact filters changed")
        records.append({**record, "comparison": _comparison(obs, fact)})
    return {
        "schema": SCHEMA,
        "authority_provenance": page["authority_provenance"],
        "corpus": page["corpus"],
        "manual_observation": obs,
        "context_query_pagination": page["pagination"],
        "context_query_exclusions": page["excluded"],
        "additional_noncurrent_records_excluded_on_page": excluded,
        "records": records,
        "documentary_only": True,
        "scientific_validation": False,
        "subject_identity_verified": False,
        "taxonomic_inference_performed": False,
        "limitations": [
            "Relations describe literal values/operators, not compatibility with a taxon.",
            "Never exclude or identify a species from a within/outside relation.",
            "An interval can describe a finite specimen sample, not the full species distribution.",
            "Life stage, sex, preservation, condition, observation/measurement method and source scope may differ and have not been verified equivalent.",
            "No unit conversion, reciprocal, denominator inference or semantic matching is performed.",
            "Observed absence must be declared by examination; absence is not missing, zero or a translated categorical label.",
            "Exact identity in the authority ledger describes the literature record, not the subject observed.",
            "The observation and independent review are external declarations; no image or model is evaluated.",
            "No aggregate score, rank, confidence or label is produced; missing records provide no evidence.",
            "Pagination refers to the context query before additional noncurrent exclusions; other pages may contain more records.",
        ],
    }


def add_arguments(parser):
    parser.add_argument("--knowledge", required=True, type=Path)
    parser.add_argument("--species-ledger", required=True, type=Path)
    parser.add_argument("--ledger-sha256", required=True)
    parser.add_argument("--corpus-sha256", required=True)
    parser.add_argument("--observation", required=True, type=Path)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)


def run_cli(parser, args):
    try:
        obs, digest = _load(args.observation, MAX_REQUEST)
        out = compare(args.knowledge, args.species_ledger, args.ledger_sha256,
                      args.corpus_sha256, obs, limit=args.limit, offset=args.offset)
        out["observation_request_sha256"] = digest
        serialized = json.dumps(out, ensure_ascii=False, sort_keys=True, allow_nan=False)
    except (ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError, OverflowError):
        parser.exit(2, "Documentary comparison blocked: invalid or mismatched local input.\n")
    print(serialized)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    run_cli(parser, parser.parse_args(argv))


if __name__ == "__main__":
    main()
