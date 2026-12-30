"""Prospective Acanthurus BR two-stage metadata gate; no pixels or training."""
from collections import Counter, defaultdict
import csv
from datetime import date
from pathlib import Path
import re

from .naso_manifest import (CONTROL_KINDS, EXCLUSION_REASONS, FIELDS as BASE_FIELDS,
                            HASH_FIELDS, HEX64, TARGET_MIN, STAGES, _https, _validate)
from .naso_field_manifest import _group_components, _private_json

SNAPSHOT = "2026-12-30"
PROTOCOL = "acanthurus_br_v1"
TAXONOMY = {159578: "Acanthurus bahianus", 159580: "Acanthurus chirurgus",
            159581: "Acanthurus coeruleus", 301914: "Acanthurus tractus",
            126750: "Acanthurus monroviae"}
TARGETS = frozenset({159578, 159580, 159581})
CONGENERS = frozenset(TAXONOMY) - TARGETS
GROUP_FIELDS = (*HASH_FIELDS, "cohort_group", "duplicate_group")
FIELDS = (*BASE_FIELDS, "cohort_group", "duplicate_group", "capture_date",
          "country_code", "exposure_status", "exposure_origin", "media_asset_url")
EXCLUSIONS = EXCLUSION_REASONS | {"prior_exposure", "exposure_unknown", "group_bridge_conflict"}
KNOWN_WAVE_ORIGINALS = 9
FIELD_DATE_MIN = "2024-01-01"
# ISO 3166-1 alpha-2; only BR vs non-BR is ever emitted.
COUNTRIES = frozenset("""AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW""".split())


def _date_valid(value):
    try:
        return isinstance(value, str) and date.fromisoformat(value).isoformat() == value
    except (ValueError, TypeError):
        return False


def _plan(path):
    try:
        p = _private_json(path)
    except OSError:
        raise ValueError("Cannot read private Acanthurus preregistration") from None
    if (not isinstance(p, dict) or set(p) != {"schema_version", "protocol",
            "taxonomy_snapshot", "planned_date", "target_aphia_ids"}
            or type(p["schema_version"]) is not int or p["schema_version"] != 1
            or p["protocol"] != PROTOCOL or p["taxonomy_snapshot"] != SNAPSHOT
            or not _date_valid(p["planned_date"]) or p["planned_date"] < SNAPSHOT):
        raise ValueError("Invalid Acanthurus preregistration")
    ids = p["target_aphia_ids"]
    if (not isinstance(ids, list) or len(ids) != len(TARGETS)
            or any(type(i) is not int or i not in TARGETS for i in ids)
            or frozenset(ids) != TARGETS):
        raise ValueError("Acanthurus target list must match the fixed preregistration")


def _row_errors(row):
    errors = _validate(row, TARGETS, taxonomy=TAXONOMY, genus="Acanthurus",
                       exclusion_reasons=EXCLUSIONS)
    included = row["disposition"] == "included"
    status, origin = row["exposure_status"], row["exposure_origin"]
    if (status, origin) not in (("not_previously_viewed", "none"),
            ("previously_viewed", "visibility_wave1"), ("previously_viewed", "other"),
            ("unknown", "unknown")):
        errors.append("invalid_exposure_declaration")
    if included and status != "not_previously_viewed":
        errors.append("prior_exposure_or_unknown_not_eligible")
    if origin == "visibility_wave1" and (
            row["modality"] != "underwater" or row["country_code"] != "BR"
            or not _date_valid(row["capture_date"])
            or row["capture_date"] >= FIELD_DATE_MIN):
        # The documented wave was Brazilian, underwater, and historical.
        # Its declared count alone still cannot prove correspondence to the
        # private original-to-group mapping.
        errors.append("known_wave_scope_mismatch")
    if not included:
        if status == "previously_viewed" and row["exclusion_reason"] != "prior_exposure":
            errors.append("prior_exposure_exclusion_required")
        if row["exclusion_reason"] == "prior_exposure" and status != "previously_viewed":
            errors.append("prior_exposure_status_required")
        if row["exclusion_reason"] == "exposure_unknown" and status != "unknown":
            errors.append("unknown_exposure_status_required")
    required_groups = included or status in ("previously_viewed", "unknown")
    for key in GROUP_FIELDS:
        if (required_groups or row[key]) and not HEX64.fullmatch(row[key]):
            code = "invalid_" + key
            if code not in errors:
                errors.append(code)
    # This is an independently reviewed, stable locator of the single media
    # asset, not merely its evidence page. Do not infer it from the page.
    if (required_groups or row["media_asset_url"]) and not _https(row["media_asset_url"]):
        errors.append("invalid_media_asset_url")
    if not included:
        if row["photo_source_url"] and not _https(row["photo_source_url"]):
            errors.append("invalid_photo_source_url")
        return errors
    if not _date_valid(row["capture_date"]):
        errors.append("invalid_capture_date")
    elif row["capture_date"] > date.today().isoformat():
        errors.append("capture_date_in_future")
    elif row["modality"] == "underwater" and row["capture_date"] < FIELD_DATE_MIN:
        errors.append("field_capture_before_cutoff")
    if row["country_code"] not in COUNTRIES:
        errors.append("invalid_country_code")
    if (row["modality"] == "underwater" and row["label_kind"] != "unseen_congener"
            and row["country_code"] != "BR"):
        errors.append("brazilian_field_context_required")
    # Prevent malformed or mixed-case genus names from slipping into other_fish.
    if (row["label_kind"] == "other_fish" and
            row["accepted_name"].split()[:1] and
            row["accepted_name"].split()[0].casefold() == "acanthurus"):
        if "invalid_other_fish_label" not in errors:
            errors.append("invalid_other_fish_label")
    return errors


# The official Open Data README documents one photo ID with six size
# variants in this exact S3 namespace. The iNaturalist Photo model constructs
# URLs from the same ID and recognises JPEG. Keep this deliberately narrow:
# no generic host/path normalization, decoding, queries or fragments.
# https://github.com/inaturalist/inaturalist-open-data/blob/dcb73862746c5ee1958121450febd41a89a1398a/README.md
# https://github.com/inaturalist/inaturalist/blob/34e593b6a6ea27d144cb0f6ef523e10c72077e63/app/models/photo.rb
_INAT_OPEN_JPEG = re.compile(
    r"https://inaturalist-open-data\.s3\.amazonaws\.com/photos/"
    r"([1-9][0-9]*)/(?:original|large|medium|small|thumb|square)\.(?:jpg|jpeg)"
)


def _media_identity(locator):
    """Internal linkage key, never a public locator or a deduced asset ID."""
    match = _INAT_OPEN_JPEG.fullmatch(locator)
    # A tuple is a separate namespace from literal URLs, not an emitted ID.
    return ("inat-open-photo", match[1]) if match else locator


def _partition(row):
    return (row["modality"], row["split"]) if row["disposition"] == "included" else None


def audit_acanthurus_manifest(manifest, plan):
    _plan(plan)
    errors, excluded = Counter(), Counter()
    rows, seen = [], set()
    rows_total = 0
    try:
        with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            if (reader.fieldnames is None or len(reader.fieldnames) != len(FIELDS)
                    or set(reader.fieldnames) != set(FIELDS)):
                raise ValueError("Invalid Acanthurus manifest schema v2: requires explicit media_asset_url column")
            for raw in reader:
                rows_total += 1
                if None in raw or any(v is None for v in raw.values()):
                    errors["wrong_column_count"] += 1
                    continue
                row = {k: v.strip() for k, v in raw.items()}
                problems = _row_errors(row)
                if row["asset_id"] in seen:
                    problems.append("repeated_asset_id")
                seen.add(row["asset_id"])
                if problems:
                    errors.update(problems)
                else:
                    rows.append(row)
                    if row["disposition"] == "excluded":
                        excluded[row["exclusion_reason"]] += 1
    except (OSError, csv.Error, UnicodeError):
        raise ValueError("Invalid private Acanthurus manifest encoding or structure") from None

    # Include valid excluded rows in linkage so a bridge via excluded records
    # cannot disappear. Never count excluded records as eligible support.
    # An exact shared source locator is evidence of potential common origin,
    # even when the curator assigned different source HMACs. Legitimate
    # multi-photo pages may share a locator, but must not inflate independent
    # source counts or cross partitions. Never return the locator itself.
    locator_sources = defaultdict(set)
    for row in rows:
        if row["photo_source_url"] and row["source_group"]:
            locator_sources[row["photo_source_url"]].add(row["source_group"])
    locator_conflict = sum(len(groups) > 1 for groups in locator_sources.values())
    # Collapse only documented iNaturalist variants and preserve exact equality
    # for every other locator. Use the same identity for all three checks,
    # including linkage through valid excluded records. Keep original rows.
    media_rows = [dict(r, media_asset_url=_media_identity(r["media_asset_url"]))
                  for r in rows]
    media_included = Counter(r["media_asset_url"] for r in media_rows if _partition(r) is not None)
    media_repeated = sum(n > 1 for n in media_included.values())
    media_captures = defaultdict(set)
    for row in media_rows:
        if row["media_asset_url"] and row["capture_group"]:
            media_captures[row["media_asset_url"]].add(row["capture_group"])
    media_capture_conflict = sum(len(groups) > 1 for groups in media_captures.values())
    components, graph = _group_components(media_rows, group_fields=(*GROUP_FIELDS, "photo_source_url", "media_asset_url"),
                                           partition_key=_partition)
    risky = {c for r, c in zip(rows, components) if r["exposure_status"] != "not_previously_viewed"}
    known = [r for r in rows if r["exposure_origin"] == "visibility_wave1"]
    linked_risk = Counter()
    captures, duplicate_captures, buckets, congener_buckets = (
        defaultdict(set), defaultdict(set), defaultdict(list), defaultdict(list))
    valid_included = []
    for row, component in zip(rows, components):
        part = _partition(row)
        if part is None:
            continue
        if component in risky:
            linked_risk[part] += 1
            continue
        valid_included.append(row)
        captures[row["capture_group"]].add((row["label_kind"], row["aphia_id"], row["accepted_name"]))
        duplicate_captures[row["duplicate_group"]].add(row["capture_group"])
        bucket = row["aphia_id"] if row["label_kind"] == "target" else row["label_kind"]
        buckets[(*part, bucket)].append((row, component))
        if row["label_kind"] == "unseen_congener":
            congener_buckets[(*part, int(row["aphia_id"]))].append(row)

    def counts(stage, split, key, minimum, label):
        cell = buckets[(stage, split, key)]
        values = [r for r, _ in cell]
        groups = {f: len({r[f] for r in values}) for f in GROUP_FIELDS}
        communities = len({c for _, c in cell})
        strata = {f: dict(sorted(Counter(r[f] for r in values).items()))
                  for f in ("specimen_condition", "life_stage", "sex", "view_orientation")}
        strata["country_scope"] = dict(sorted(Counter(
            "BR" if r["country_code"] == "BR" else "non_BR" for r in values).items()))
        required = {"capture_group": minimum, "source_group": 2, "cohort_group": 2}
        if stage == "underwater":
            required.update(photographer_group=5, site_group=2)
        passes = (all(groups[f] >= n for f, n in required.items()) and communities >= 2)
        return {"modality": stage, "split": split, "label": label, "images": len(values),
                "image_counts_by_declared_stratum": strata, "distinct_declared_groups": groups,
                "minimum_declared_groups": required, "declared_connected_components": communities,
                "minimum_connected_components": 2, "passes_declared_support": passes}

    support = []
    congener_support = []
    for (stage, split), minimum in TARGET_MIN.items():
        support.extend(counts(stage, split, str(i), minimum, TAXONOMY[i]) for i in sorted(TARGETS))
        if split != "train":
            support.extend(counts(stage, split, kind, 10, kind) for kind in CONTROL_KINDS)
            for i in sorted(CONGENERS):
                rs = congener_buckets[(stage, split, i)]
                congener_support.append({"modality": stage, "split": split, "accepted_name": TAXONOMY[i],
                    "capture_groups": len({r["capture_group"] for r in rs}),
                    "brazilian_capture_groups": len({r["capture_group"] for r in rs if r["country_code"] == "BR"}),
                    "non_brazilian_capture_groups": len({r["capture_group"] for r in rs if r["country_code"] != "BR"})})
    conflict = sum(len(v) > 1 for v in captures.values())
    duplicate_conflict = sum(len(v) > 1 for v in duplicate_captures.values())
    known_complete = len(known) == KNOWN_WAVE_ORIGINALS
    contract_ok = (not errors and not conflict and not duplicate_conflict and
                   not locator_conflict and not media_repeated and not media_capture_conflict and not graph["cross_partition_components"] and not linked_risk and known_complete)
    support_ok = all(x["passes_declared_support"] for x in support)
    stage_gates = {stage: "ready_for_private_pixel_review" if contract_ok and all(
        x["passes_declared_support"] for x in support if x["modality"] == stage
    ) else "blocked" for stage in STAGES}
    if stage_gates["controlled"] == "blocked":
        stage_gates["underwater"] = "blocked"
    fish = [r for r in valid_included if r["modality"] == "underwater" and r["label_kind"] != "nonfish"]
    matched = sum(all(r[f] == "verified" for f in ("full_frame_review", "fish_only_review",
                                                    "background_only_review")) for r in fish)
    return {
        "schema_version": 2, "protocol": PROTOCOL, "taxonomy_snapshot": SNAPSHOT,
        "target_classes": [{"aphia_id": i, "accepted_name": TAXONOMY[i]} for i in sorted(TARGETS)],
        "rows_total": rows_total, "included_valid_rows": len(valid_included),
        "included_structurally_valid_before_exposure_linkage": len(valid_included) + sum(linked_risk.values()),
        "excluded_valid_rows": sum(excluded.values()), "exclusion_counts": dict(sorted(excluded.items())),
        "validation_errors": dict(sorted(errors.items())), "declared_group_graph": graph,
        "conflicting_capture_label_groups": conflict, "duplicate_groups_with_multiple_capture_ids": duplicate_conflict,
        "source_locators_with_multiple_source_groups": locator_conflict,
        "media_locators_repeated_among_included_rows": media_repeated,
        "media_locators_with_multiple_capture_groups": media_capture_conflict,
        "prior_exposure": {"known_wave_declared_originals": len(known),
            "known_wave_expected_originals": KNOWN_WAVE_ORIGINALS, "known_wave_count_complete": known_complete,
            "linked_risk_included_rows": [{"modality": stage, "split": split, "rows": n}
                                          for (stage, split), n in sorted(linked_risk.items())],
            "private_mapping_verified": False, "pretraining_contamination_excluded": False},
        "support": support, "unseen_congener_support_by_taxon": congener_support,
        "metadata_contract_ok": contract_ok, "declared_support_ok": support_ok,
        "metadata_gate": "ready_for_private_pixel_review" if contract_ok and support_ok else "blocked",
        "stage_gates": stage_gates, "field_capture_date_minimum": FIELD_DATE_MIN,
        "underwater_matched_views": {"eligible_originals": len(fish), "declared_complete_review_sets": matched,
                                     "declared_complete_review": bool(fish) and matched == len(fish)},
        "pixel_review_completed": False, "training_authorized_by_audit": False,
        "scientific_accuracy_measured": False, "controlled_transfer_validated": False,
        "cross_stage_pixel_independence_verified": False, "congener_contrast_verified": False,
        "limitations": [
            "HMAC-shaped declarations, distinct cohorts and graph components do not prove identity or sampling independence.",
            "Exact shared source URLs are conservative linkage evidence, not pixel deduplication or canonicalized URL identity.",
            "Media-specific URLs are curator declarations; exact equality and documented iNaturalist Open Data JPEG size variants detect reuse, but other URLs, hosts, query strings, mirrors, edits or transforms may still show the same image.",
            "Nine exposure entries do not prove actual correspondence to the known wave; verify the private mapping and HMACs.",
            "Date cutoff is for field rows only and does not establish absence of pretraining contamination.",
            "Controls have separate accepted taxon counts; pooled type support is not proof of each congener contrast.",
            "Non-Brazilian congener field controls are permitted; other field rows must declare BR. Controlled conditions remain separate.",
            "No pixels, masks, labels from pixels, rights authenticity, training or accuracy measured.",
        ],
    }
