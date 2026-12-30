"""Prospective field-only metadata audit, distinct from controlled transfer.

Reuses existing Naso row-level rights/label checks. Output is aggregate
declarations, not a validation of biology, legal rights, pixels or independence.
"""
from collections import Counter, defaultdict
import csv
from datetime import date
import json
from pathlib import Path

from .naso_manifest import (FIELDS, HASH_FIELDS, HEX64, NASO, SNAPSHOT, EXCLUSION_REASONS, _validate)
from .provenance import file_sha256

PROTOCOL = "naso_field_v1"
CANDIDATES = frozenset({219671, 219665, 219668, 219672})
ELEGANS = 278005
LITURATUS = 219665
FIELD_SPLITS = {"underwater": ("train", "validation", "test")}
FIELD_FIELDS = (*FIELDS, "duplicate_group")
FIELD_EXCLUSION_REASONS = EXCLUSION_REASONS | {"group_bridge_conflict"}
GROUP_FIELDS = (*HASH_FIELDS, "duplicate_group")
TARGET_MIN = {"train": 30, "validation": 15, "test": 20}
CONTROL_BUCKETS = ("unseen_elegans", "other_unseen_congener", "other_fish", "nonfish")
BASIS_CATEGORIES = frozenset({"metadata", "biological", "rights"})


def _private_json(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError
            result[key] = value
        return result
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"),
                          object_pairs_hook=unique_object)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Invalid private preregistration JSON") from None


def _valid_basis(value, text_key):
    if not isinstance(value, dict) or set(value) != {"categories", text_key}:
        return False
    categories, text = value["categories"], value[text_key]
    return (isinstance(categories, list) and bool(categories)
            and all(isinstance(c, str) and c in BASIS_CATEGORIES for c in categories)
            and len(set(categories)) == len(categories)
            and isinstance(text, str) and bool(text.strip()))


def _parse_field_plan(plan, rationale):
    p = _private_json(plan)
    if not isinstance(p, dict) or set(p) != {
        "schema_version", "protocol", "taxonomy_snapshot", "planned_date",
        "target_aphia_ids", "rationale_sha256",
    }:
        raise ValueError("Invalid field-only preregistration fields")
    if type(p["schema_version"]) is not int or p["schema_version"] != 1 or p["protocol"] != PROTOCOL:
        raise ValueError("Unsupported field-only preregistration protocol")
    if p["taxonomy_snapshot"] != SNAPSHOT:
        raise ValueError("Expected the documented WoRMS snapshot")
    try:
        if (not isinstance(p["planned_date"], str)
                or date.fromisoformat(p["planned_date"]).isoformat() != p["planned_date"]
                or p["planned_date"] < SNAPSHOT):
            raise ValueError
    except (TypeError, ValueError):
        raise ValueError("Invalid field-only preregistration date") from None
    ids = p["target_aphia_ids"]
    if (not isinstance(ids, list) or not 3 <= len(ids) <= 4
            or any(type(i) is not int or i not in CANDIDATES for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("Field targets require 3–4 distinct provisional candidate AphiaIDs")
    if (not isinstance(p["rationale_sha256"], str)
            or not HEX64.fullmatch(p["rationale_sha256"])
            or p["rationale_sha256"] != file_sha256(rationale)):
        raise ValueError("Private rationale does not match the registered digest")
    r = _private_json(rationale)
    if not isinstance(r, dict) or set(r) != {"selection_basis", "omissions"}:
        raise ValueError("Invalid private field selection rationale fields")
    if not _valid_basis(r["selection_basis"], "detail"):
        raise ValueError("Private selection rationale requires a nonempty permitted evidence basis")
    omitted = CANDIDATES - set(ids)
    if (not isinstance(r["omissions"], dict)
            or set(r["omissions"]) != {str(i) for i in omitted}
            or any(not _valid_basis(v, "reason") for v in r["omissions"].values())):
        raise ValueError("Private rationale must explain every omitted provisional candidate")
    return frozenset(ids)


def _row_bucket(row):
    kind = row["label_kind"]
    if kind == "target":
        return row["aphia_id"]
    if kind == "unseen_congener":
        return "unseen_elegans" if row["aphia_id"] == str(ELEGANS) else "other_unseen_congener"
    return kind


def _group_components(rows, *, group_fields=GROUP_FIELDS,
                      partition_key=lambda row: row["split"]):
    """Transitive graph of declared canonical groups; no assignments proposed."""
    parent = list(range(len(rows)))
    sizes = [1] * len(rows)
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    def union(i, j):
        i, j = root(i), root(j)
        if i == j:
            return
        if sizes[i] < sizes[j]:
            i, j = j, i
        parent[j] = i
        sizes[i] += sizes[j]
    first = {}
    partitions = {field: defaultdict(set) for field in group_fields}
    for i, row in enumerate(rows):
        for field in group_fields:
            if row[field]:
                key = (field, row[field])
                union(i, first.setdefault(key, i))
                part = partition_key(row)
                if part is not None:
                    partitions[field][row[field]].add(part)
    components = [root(i) for i in range(len(rows))]
    splits = defaultdict(set)
    component_sizes = Counter(components)
    for row, component in zip(rows, components):
        part = partition_key(row)
        if part is not None:
            splits[component].add(part)
    return components, {
        "cross_partition_group_counts": {
            field: sum(len(parts) > 1 for parts in groups.values())
            for field, groups in partitions.items()
        },
        "connected_components": len(component_sizes),
        "largest_connected_component_images": max(component_sizes.values(), default=0),
        "cross_partition_components": sum(len(parts) > 1 for parts in splits.values()),
    }


def _test_shared_sites(rows, targets, contract_ok, support_ok):
    test = [r for r in rows if r["split"] == "test"]
    by_bucket = defaultdict(list)
    for r in test:
        by_bucket[_row_bucket(r)].append(r)
    target_sites = {i: {r["site_group"] for r in by_bucket[str(i)]} for i in targets}
    context = []
    for i in sorted(targets):
        other_sites = set().union(*(sites for j, sites in target_sites.items() if j != i))
        shared = target_sites[i] & other_sites
        context.append({"accepted_name": NASO[i], "test_sites_shared_with_other_targets": len(shared),
                        "minimum_shared_sites": 2, "passes_declared_support": len(shared) >= 2})
    elegans = by_bucket["unseen_elegans"]
    lituratus = by_bucket[str(LITURATUS)]
    shared = ({r["site_group"] for r in lituratus} & {r["site_group"] for r in elegans})
    n_lituratus = len({r["capture_group"] for r in lituratus if r["site_group"] in shared})
    n_elegans = len({r["capture_group"] for r in elegans if r["site_group"] in shared})
    selected = LITURATUS in targets
    raw_support = selected and len(shared) >= 2 and n_lituratus >= 10 and n_elegans >= 10
    supported = contract_ok and support_ok and raw_support
    return {
        "target_shared_sites": context,
        "lituratus_elegans": {
            "lituratus_selected": selected,
            "test_shared_sites": len(shared),
            "lituratus_capture_groups_at_shared_sites": n_lituratus,
            "elegans_capture_groups_at_shared_sites": n_elegans,
            "minimum_shared_sites": 2,
            "minimum_capture_groups_per_taxon_at_shared_sites": 10,
            "declared_shared_site_counts_meet_minimum": raw_support,
            "declared_shared_site_support_ok": supported,
            "challenge_status": ("declared_support_for_private_review" if supported else
                                 "unverified_lituratus_not_selected" if not selected else
                                 "unverified_metadata_contract_or_support" if not contract_ok or not support_ok
                                 else "unverified_missing_shared_site_support"),
            "anatomy_robustness_validated": False,
        },
    }


def audit_naso_field_manifest(manifest, plan, rationale):
    targets = _parse_field_plan(plan, rationale)
    errors, excluded = Counter(), Counter()
    included = []
    seen = set()
    rows_total = 0
    with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if (reader.fieldnames is None or len(reader.fieldnames) != len(FIELD_FIELDS)
                or set(reader.fieldnames) != set(FIELD_FIELDS)):
            raise ValueError("Manifest fields differ from the documented field-only Naso schema")
        for raw in reader:
            rows_total += 1
            if None in raw or any(value is None for value in raw.values()):
                errors["wrong_column_count"] += 1
                continue
            row = {key: value.strip() for key, value in raw.items()}
            problems = _validate(row, targets, split_options=FIELD_SPLITS,
                                 exclusion_reasons=FIELD_EXCLUSION_REASONS)
            if row["modality"] != "underwater":
                problems.append("field_only_modality_required")
            if row["duplicate_group"] and not HEX64.fullmatch(row["duplicate_group"]):
                problems.append("invalid_duplicate_group")
            if row["asset_id"] in seen:
                problems.append("repeated_asset_id")
            seen.add(row["asset_id"])
            if problems:
                errors.update(problems)
            elif row["disposition"] == "excluded":
                excluded[row["exclusion_reason"]] += 1
            else:
                included.append(row)

    components, graph = _group_components(included)
    captures, duplicate_captures = defaultdict(set), defaultdict(set)
    buckets = defaultdict(list)
    other_congeners = defaultdict(list)
    for row, component in zip(included, components):
        captures[row["capture_group"]].add((row["label_kind"], row["aphia_id"], row["accepted_name"]))
        if row["duplicate_group"]:
            duplicate_captures[row["duplicate_group"]].add(row["capture_group"])
        bucket = _row_bucket(row)
        buckets[(row["split"], bucket)].append((row, component))
        if bucket == "other_unseen_congener":
            other_congeners[(row["split"], int(row["aphia_id"]))].append(row)
    conflicting_captures = sum(len(labels) > 1 for labels in captures.values())
    duplicates_multiple_captures = sum(len(groups) > 1 for groups in duplicate_captures.values())
    support = []
    for split, required in TARGET_MIN.items():
        labels = [(str(i), NASO[i], required) for i in sorted(targets)]
        if split != "train":
            labels += [(kind, kind, 10) for kind in CONTROL_BUCKETS]
        for key, label, minimum in labels:
            cell = buckets[(split, key)]
            rows = [r for r, _ in cell]
            groups = {field: len({r[field] for r in rows if r[field]}) for field in GROUP_FIELDS}
            n_components = len({component for _, component in cell})
            passes = (groups["capture_group"] >= minimum and groups["source_group"] >= 2
                      and groups["photographer_group"] >= 5 and groups["site_group"] >= 2
                      and n_components >= 5)
            strata = {field: dict(sorted(Counter(r[field] for r in rows).items()))
                      for field in ("specimen_condition", "life_stage", "sex", "view_orientation")}
            support.append({
                "split": split, "label": label, "images": len(rows),
                "image_counts_by_declared_stratum": strata,
                "distinct_declared_groups": groups, "declared_connected_components": n_components,
                "minimum_capture_groups": minimum, "minimum_source_groups": 2,
                "minimum_photographer_groups": 5, "minimum_site_groups": 2,
                "minimum_connected_components": 5, "passes_declared_support": passes,
            })
    congener_support = [
        {"split": split, "accepted_name": NASO[aphia], "images": len(rows),
         "capture_groups": len({r["capture_group"] for r in rows})}
        for (split, aphia), rows in sorted(other_congeners.items())
    ]
    contract_ok = (not errors and not conflicting_captures and not duplicates_multiple_captures
                   and not graph["cross_partition_components"])
    support_ok = all(cell["passes_declared_support"] for cell in support)
    test_fish = [r for r in included if r["split"] == "test" and r["label_kind"] != "nonfish"]
    complete_masks = sum(all(r[field] == "verified" for field in
                        ("full_frame_review", "fish_only_review", "background_only_review"))
                        for r in test_fish)
    return {
        "schema_version": 1, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
        "target_classes": [{"aphia_id": i, "accepted_name": NASO[i]} for i in sorted(targets)],
        "omitted_provisional_candidates": len(CANDIDATES - targets),
        "rationale_structurally_present": True,
        "rows_total": rows_total, "included_valid_rows": len(included),
        "excluded_valid_rows": sum(excluded.values()), "exclusion_counts": dict(sorted(excluded.items())),
        "validation_errors": dict(sorted(errors.items())),
        "declared_group_graph": graph,
        "conflicting_capture_label_groups": conflicting_captures,
        "duplicate_groups_with_multiple_capture_ids": duplicates_multiple_captures,
        "included_rows_without_declared_duplicate_group": sum(not r["duplicate_group"] for r in included),
        "support": support, "other_unseen_congener_support_by_taxon": congener_support,
        "shared_site_challenges": _test_shared_sites(included, targets, contract_ok, support_ok),
        "metadata_contract_ok": contract_ok, "declared_support_ok": support_ok,
        "metadata_gate": "ready_for_private_pixel_review" if contract_ok and support_ok else "blocked",
        "test_matched_views": {
            "eligible_originals": len(test_fish), "declared_complete_review_sets": complete_masks,
            "declared_complete_review": bool(test_fish) and complete_masks == len(test_fish),
        },
        "pixel_review_completed": False, "cross_stage_pixel_independence_verified": False,
        "controlled_transfer_validated": False, "training_authorized_by_audit": False,
        "scientific_accuracy_measured": False, "anatomy_robustness_validated": False,
        "limitations": [
            "Field-only alternative after qualitative anatomy; does not change controlled-transfer gate.",
            "Declared HMAC groups/components and review flags do not establish independent biological identity, rights or labels.",
            "No image bytes, duplicate detection, mask review, or model output examined.",
            "Verify against controlled-stage images and audit all pixel near duplicates before any training.",
            "Shared-site and matched-view counts describe support only, not a validated confound control.",
            "The private rationale is structurally present and hashed, not verified for scientific content.",
        ],
    }
