"""Metadata-only preregistration audit: Naso, controlled then external underwater.

The checks validate declarations, not identity, truth, image rights or model
performance. Neither private input values nor inferred assignments are emitted.
"""
from collections import Counter, defaultdict
import csv
import json
from datetime import date
from pathlib import Path
import re
from urllib.parse import urlsplit

# WoRMS accepted Species snapshot 2026-12-29. This is a versioned universe,
# not the class set and not a guarantee that older specimen labels are correct.
NASO = {
    219673: "Naso annulatus", 219664: "Naso brachycentron",
    219671: "Naso brevirostris", 278003: "Naso caeruleacauda",
    278004: "Naso caesius", 278005: "Naso elegans",
    219666: "Naso fageni", 219667: "Naso hexacanthus",
    219665: "Naso lituratus", 278006: "Naso lopezi",
    278007: "Naso maculatus", 278008: "Naso mcdadei",
    219674: "Naso minor", 278009: "Naso reticulatus",
    712903: "Naso tergus", 219670: "Naso thynnoides",
    278010: "Naso tonganus", 219675: "Naso tuberosus",
    344669: "Naso unicolor", 219668: "Naso unicornis",
    219672: "Naso vlamingii",
}
SNAPSHOT = "2026-12-29"
STAGES = ("controlled", "underwater")
SPLITS = {"controlled": ("train", "validation", "test"),
          "underwater": ("test",)}
TARGET_MIN = {("controlled", "train"): 20,
              ("controlled", "validation"): 10,
              ("controlled", "test"): 20,
              ("underwater", "test"): 20}
CONTROL_KINDS = ("unseen_congener", "other_fish", "nonfish")
ALLOWED_LICENSES = frozenset({"CC0-1.0", "CC-BY-1.0", "CC-BY-2.0", "CC-BY-2.5",
                              "CC-BY-3.0", "CC-BY-3.0-AU", "CC-BY-4.0",
                              "PDM-1.0", "PD"})
EXCLUSION_REASONS = frozenset({
    "license_unknown_or_restricted", "label_ambiguous_or_unverified",
    "modality_unsuitable", "identity_or_source_unknown", "duplicate",
    "outside_protocol", "image_quality", "other_reviewed",
})
HASH_FIELDS = ("capture_group", "source_group", "photographer_group", "site_group")
FIELDS = ("asset_id", "modality", "disposition", "exclusion_reason", "split",
          "label_kind", "aphia_id", "accepted_name", "label_review",
          "label_evidence_url", "license", "rights_review", "rights_evidence_url",
          "photo_source_url", "attribution", *HASH_FIELDS,
          "specimen_condition", "life_stage", "sex", "view_orientation",
          "full_frame_review", "fish_only_review", "background_only_review")
HEX64 = re.compile(r"[0-9a-f]{64}\Z")
POSITIVE_INT = re.compile(r"[1-9][0-9]*\Z")


def _parse_plan(path):
    def unique_object(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("Duplicate key in preregistration JSON")
            obj[key] = value
        return obj
    p = json.loads(Path(path).read_text(encoding="utf-8"),
                   object_pairs_hook=unique_object)
    if not isinstance(p, dict) or set(p) != {
        "schema_version", "taxonomy_snapshot", "planned_date", "target_aphia_ids"
    }:
        raise ValueError("Invalid preregistration fields")
    if type(p["schema_version"]) is not int or p["schema_version"] != 1:
        raise ValueError("Unsupported preregistration schema version")
    if p["taxonomy_snapshot"] != SNAPSHOT:
        raise ValueError("Expected the documented WoRMS snapshot")
    try:
        if not isinstance(p["planned_date"], str) or date.fromisoformat(
                p["planned_date"]).isoformat() != p["planned_date"]:
            raise ValueError
        if p["planned_date"] < SNAPSHOT:
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Invalid preregistration date") from None
    ids = p["target_aphia_ids"]
    if (not isinstance(ids, list) or not 3 <= len(ids) <= 10
            or any(type(i) is not int or i not in NASO for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Target list must contain 3–10 distinct accepted Naso AphiaIDs")
    return frozenset(ids)


def _https(value):
    try:
        parsed = urlsplit(value)
        return (parsed.scheme == "https" and bool(parsed.hostname)
                and not parsed.username and not parsed.password
                and not any(c.isspace() or ord(c) < 32 for c in value))
    except ValueError:
        return False


def _validate(row, targets, *, split_options=None, exclusion_reasons=None,
              taxonomy=NASO, genus="Naso"):
    """Return field-based reason codes only; never interpolate private values."""
    errors = []
    if not HEX64.fullmatch(row["asset_id"]):
        errors.append("asset_id_not_hmac")
    if row["modality"] not in STAGES:
        errors.append("invalid_modality")
    if row["disposition"] == "excluded":
        if row["split"]:
            errors.append("excluded_row_assigned_split")
        allowed_exclusions = EXCLUSION_REASONS if exclusion_reasons is None else exclusion_reasons
        if row["exclusion_reason"] not in allowed_exclusions:
            errors.append("invalid_exclusion_reason")
        return errors
    if row["disposition"] != "included":
        return errors + ["invalid_disposition"]
    if row["exclusion_reason"]:
        errors.append("included_row_has_exclusion")
    partitions = SPLITS if split_options is None else split_options
    if row["split"] not in partitions.get(row["modality"], ()):
        errors.append("invalid_stage_split")
    if row["license"] not in ALLOWED_LICENSES or row["rights_review"] != "verified":
        errors.append("rights_not_explicitly_eligible")
    for key in ("rights_evidence_url", "photo_source_url", "label_evidence_url"):
        if not _https(row[key]):
            errors.append("invalid_" + key)
    if not row["attribution"]:
        errors.append("missing_attribution")
    if row["label_review"] != "verified_double":
        errors.append("label_not_doubly_verified")
    for key in HASH_FIELDS:
        required = key in ("capture_group", "source_group") or row["modality"] == "underwater"
        if (required or row[key]) and not HEX64.fullmatch(row[key]):
            errors.append("invalid_" + key)
    kind = row["label_kind"]
    id_str = row["aphia_id"]
    if kind not in ("target", *CONTROL_KINDS):
        errors.append("invalid_label_kind")
    elif kind == "nonfish":
        if id_str or row["accepted_name"]:
            errors.append("nonfish_requires_blank_taxon")
    else:
        if not POSITIVE_INT.fullmatch(id_str) or len(id_str) > 12:
            errors.append("invalid_aphia_id")
        else:
            aphia = int(id_str)
            if kind == "target" and aphia not in targets:
                errors.append("target_not_preregistered")
            if kind == "unseen_congener" and (aphia not in taxonomy or aphia in targets):
                errors.append("invalid_unseen_congener")
            if kind in ("target", "unseen_congener") and taxonomy.get(aphia) != row["accepted_name"]:
                errors.append("accepted_name_mismatch")
            if kind == "other_fish" and (aphia in taxonomy
                    or row["accepted_name"].startswith(genus + " ")
                    or len(row["accepted_name"].split()) != 2):
                errors.append("invalid_other_fish_label")
    if kind == "nonfish":
        for key in ("specimen_condition", "life_stage", "sex", "view_orientation"):
            if row[key] != "not_applicable":
                errors.append("invalid_" + key)
    else:
        allowed_condition = ("preserved", "fresh", "live_controlled") if row["modality"] == "controlled" else ("live_underwater",)
        if row["specimen_condition"] not in allowed_condition:
            errors.append("invalid_specimen_condition")
        if row["life_stage"] not in ("juvenile", "subadult", "adult", "unknown"):
            errors.append("invalid_life_stage")
        if row["sex"] not in ("male", "female", "unknown"):
            errors.append("invalid_sex")
        if row["view_orientation"] not in (("lateral",) if row["modality"] == "controlled"
                                           else ("lateral", "oblique", "not_observable")):
            errors.append("invalid_view_orientation")
    matched_required = row["modality"] == "underwater" and kind != "nonfish"
    if row["full_frame_review"] not in ("pending", "verified"):
        errors.append("invalid_full_frame_review")
    for key in ("fish_only_review", "background_only_review"):
        if row[key] not in (("pending", "verified") if matched_required else ("not_applicable",)):
            errors.append("invalid_" + key)
    if kind in CONTROL_KINDS and row["split"] == "train":
        errors.append("heldout_control_in_training")
    return errors


def audit_naso_manifest(manifest, plan):
    targets = _parse_plan(plan)
    errors, excluded = Counter(), Counter()
    included = []
    seen = set()
    rows_total = 0
    with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if (reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS)
                or set(reader.fieldnames) != set(FIELDS)):
            raise ValueError("Manifest fields differ from the documented Naso schema")
        for raw in reader:
            rows_total += 1
            if None in raw or any(value is None for value in raw.values()):
                errors["wrong_column_count"] += 1
                continue
            row = {key: value.strip() for key, value in raw.items()}
            problems = _validate(row, targets)
            if row["asset_id"] in seen:
                problems.append("repeated_asset_id")
            seen.add(row["asset_id"])
            if problems:
                errors.update(problems)
            elif row["disposition"] == "excluded":
                excluded[row["exclusion_reason"]] += 1
            else:
                included.append(row)

    # Overlaps are counted across both stages AND splits (including test/test).
    # Namespaces remain separate; an asset, person and site are not interchangeable.
    partitions = {field: defaultdict(set) for field in HASH_FIELDS}
    captures = defaultdict(set)
    buckets = defaultdict(list)
    for row in included:
        part = (row["modality"], row["split"])
        for field in HASH_FIELDS:
            if row[field]:
                partitions[field][row[field]].add(part)
        label = (row["label_kind"], row["aphia_id"], row["accepted_name"])
        captures[row["capture_group"]].add(label)
        bucket_label = row["aphia_id"] if row["label_kind"] == "target" else row["label_kind"]
        buckets[(*part, bucket_label)].append(row)
    overlaps = {field: sum(len(parts) > 1 for parts in values.values())
                for field, values in partitions.items()}
    conflicting_captures = sum(len(labels) > 1 for labels in captures.values())

    # Counts do not prove independence. Distinct declared HMAC groups are
    # necessary but not sufficient; unrecognized duplicate specimens remain possible.
    support = []
    for (stage, split), required in TARGET_MIN.items():
        labels = [(str(i), NASO[i], required) for i in sorted(targets)]
        if split != "train":
            labels += [(kind, kind, 10) for kind in CONTROL_KINDS]
        for key, label, minimum in labels:
            rows = buckets[(stage, split, key)]
            groups = {f: len({r[f] for r in rows if r[f]}) for f in HASH_FIELDS}
            passes = (groups["capture_group"] >= minimum
                      and groups["source_group"] >= 2
                      and (stage != "underwater" or
                           (groups["photographer_group"] >= 5 and groups["site_group"] >= 2)))
            strata = {field: dict(sorted(Counter(r[field] for r in rows).items()))
                      for field in ("specimen_condition", "life_stage", "sex", "view_orientation")}
            support.append({"modality": stage, "split": split, "label": label,
                            "image_counts_by_declared_stratum": strata,
                            "images": len(rows), "distinct_declared_groups": groups,
                            "minimum_capture_groups": minimum,
                            "minimum_source_groups": 2,
                            "minimum_photographer_groups": 5 if stage == "underwater" else None,
                            "minimum_site_groups": 2 if stage == "underwater" else None,
                            "passes_declared_support": passes})

    contract_ok = not errors and not conflicting_captures and not any(overlaps.values())
    support_ok = all(item["passes_declared_support"] for item in support)
    stage_gates = {stage: "ready_for_private_pixel_review" if contract_ok and all(
        item["passes_declared_support"] for item in support if item["modality"] == stage
    ) else "blocked" for stage in STAGES}
    underwater_fish = [r for r in included if r["modality"] == "underwater"
                       and r["label_kind"] != "nonfish"]
    matched_reviewed = sum(all(r[key] == "verified" for key in (
        "full_frame_review", "fish_only_review", "background_only_review"
    )) for r in underwater_fish)
    return {
        "schema_version": 1,
        "taxonomy_snapshot": SNAPSHOT,
        "target_classes": [{"aphia_id": i, "accepted_name": NASO[i]} for i in sorted(targets)],
        "rows_total": rows_total,
        "included_valid_rows": len(included),
        "excluded_valid_rows": sum(excluded.values()),
        "exclusion_counts": dict(sorted(excluded.items())),
        "validation_errors": dict(sorted(errors.items())),
        "cross_partition_group_counts": overlaps,
        "conflicting_capture_label_groups": conflicting_captures,
        "support": support,
        "metadata_contract_ok": contract_ok,
        "declared_support_ok": support_ok,
        "stage_gates": stage_gates,
        "metadata_gate": "ready_for_private_pixel_review" if contract_ok and support_ok else "blocked",
        "underwater_matched_views": {
            "eligible_originals": len(underwater_fish),
            "declared_complete_review_sets": matched_reviewed,
            "declared_complete_review": bool(underwater_fish)
                and matched_reviewed == len(underwater_fish),
            "scope": "One private original/asset per matched set; no pixels or masks verified.",
        },
        "pixel_review_completed": False,
        "training_authorized_by_audit": False,
        "scientific_accuracy_measured": False,
        "limitations": [
            "Declared hashes do not prove biological identity or independent sampling.",
            "Review flags and URLs do not establish license or accepted identity automatically.",
            "Run pixel leakage and near-duplicate audits and adjudicate candidates before training.",
            "No image bytes, labels from pixels, model output or scientific accuracy examined.",
        ],
    }
