"""Offline documentary context for dual-query nominal lists; no photo inference."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

from . import taxonomic_context as c
from .taxonomic_reconcile import HEX64, _unique, _invalid_constant

SCHEMA = "finder-source-photo-dual-query-v1"
ONNX_SCHEMA = "finder-source-photo-query-v1"
# Pinned producer contract, duplicated here to preserve the stdlib-only
# documentary reader (no numerical/encoder dependency).
ONNX_ENCODER = {
    "name": "facebook/dinov2-small",
    "revision": "ed25f3a31f01632728cabb09d1542f84ab7b0056",
    "weights_sha256": "ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1",
    "config_sha256": "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d",
    "backend": "onnx_fp32_cpu",
    "graph_sha256": "f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356",
    "required_runtime_version": "1.22.1",
}
SINGLE_EXCLUDED = ("unknown_rejection_validated", "supported_taxonomic_rank",
                   "identified_taxon", "pretraining_overlap", "encoders", "agreement")
USAGE = "development_only_not_independent"
NAMES = {"Acanthurus bahianus": 159578, "Acanthurus chirurgus": 159580,
         "Acanthurus coeruleus": 159581, "Acanthurus tractus": 301914}
CONTROL = "Acanthurus tractus"
CHARACTERS = (
    "caudal_posterior_margin_colour", "dorsal_margin_colour", "vertical_body_bars",
    "caudal_peduncle_colour", "caudal_base_colour", "body_ground_colour", "body_pattern",
    "body_profile", "caudal_fin_shape", "anal_margin_colour", "pectoral_fin_colour",
    "dorsal_fin_pattern",
)
OBSERVATIONS = {"lateral", "extended_lateral"}
MAX_QUERY = 64 * 1024
BASENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
FIELDS = ("schema", "status", "reason", "usage", "model_eligible", "training_performed",
          "scientific_validation", "independence_certified", "confidence", "unknown_rejection_validated",
          "supported_taxonomic_rank", "identified_taxon", "pretraining_overlap", "origin", "view_rule",
          "registry_sha256", "boxes_sha256", "encoders", "reviewed_gallery_assets",
          "excluded_gallery_assets", "supported_target_taxa", "control_reference_assets",
          "control_missing", "candidate_reference_assets", "candidates", "agreement")


def need(condition):
    if not condition:
        raise c.ContextError("Invalid or mismatched documentary input")


def keys(obj, fields):
    need(isinstance(obj, dict) and set(obj) == set(fields))


def sha(value):
    return isinstance(value, str) and HEX64.fullmatch(value) is not None


def exists(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def private_query(root, filename, pin):
    # Small stdlib-only equivalent of the owner-only, no-follow query-input
    # contract. Read the actual opened bytes once, not a re-opened path.
    p = Path(root)
    need(os.name == "posix" and hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
         and p.is_absolute() and p != Path("/") and ".." not in p.parts and ".git" not in p.parts
         and isinstance(filename, str) and BASENAME.fullmatch(filename) is not None and sha(pin))
    fd = opened = None
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    try:
        fd = os.open("/", flags)
        for component in ("", *p.parts[1:]):
            if component:
                new = os.open(component, flags, dir_fd=fd)
                os.close(fd)
                fd = new
            need(not exists(fd, ".git") and not all(exists(fd, x) for x in ("HEAD", "objects", "refs")))
        info = os.fstat(fd)
        need(info.st_uid == os.getuid() and not info.st_mode & 0o077)
        opened = os.open(filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        before = os.fstat(opened)
        need(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid()
             and not before.st_mode & 0o077 and before.st_nlink == 1 and 0 < before.st_size <= MAX_QUERY)
        with os.fdopen(opened, "rb") as stream:
            opened = None
            raw = stream.read(MAX_QUERY + 1)
            after = os.fstat(stream.fileno())
        need(len(raw) == before.st_size == after.st_size and 0 < len(raw) <= MAX_QUERY
             and (before.st_mtime_ns, before.st_ctime_ns, before.st_nlink)
             == (after.st_mtime_ns, after.st_ctime_ns, after.st_nlink)
             and hashlib.sha256(raw).hexdigest() == pin)
    finally:
        if opened is not None:
            os.close(opened)
        if fd is not None:
            os.close(fd)
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_constant)


COPY_SCREEN_FIELDS = ("mode", "status", "compared_reference_assets", "hash_candidates",
                      "geometry_candidates", "geometry_featureless_pairs",
                      "candidate_reference_assets", "confirmed_duplicates",
                      "independence_certified")


def validate_copy_screen(screen, selected, minimum, available, withheld_by_context=False):
    # Validate the gallery or separate documentary copy screen; stdlib-only.
    keys(screen, COPY_SCREEN_FIELDS)
    mode, status = screen["mode"], screen["status"]
    need(mode in ("off", "hash", "hash_geometry") and
         screen["confirmed_duplicates"] is False and screen["independence_certified"] is False)
    count_fields = COPY_SCREEN_FIELDS[2:7]
    need(all(type(screen[x]) is int and 0 <= screen[x] <= 128 for x in count_fields))
    compared, hashed, geometric, featureless, candidates = (screen[x] for x in count_fields)
    need(max(hashed, geometric) <= candidates <= min(compared, hashed+geometric)
         and geometric + featureless <= compared)
    if mode == "off":
        need(status == "not_run" and compared == hashed == geometric == featureless == candidates == 0)
        return False
    if mode == "hash":
        need(geometric == featureless == 0)
    expected = "review_required" if candidates else "no_candidates" if compared else "no_references"
    need(status == expected and minimum <= compared <= available)
    if candidates:
        # The producer withholds the entire ranking pending review, without
        # erasing support or claiming confirmed copies.
        need(selected == 0)
        return True
    need(selected == 0 if withheld_by_context else compared == selected)
    return False


def nominal_names(obj, *, onnx=False):
    need(isinstance(obj, dict))
    extension = tuple(k for k in ("copy_screen", "context_copy_screen", "rights_hold_manifest_sha256") if k in obj)
    if onnx:
        keys(obj, (*(k for k in FIELDS if k not in SINGLE_EXCLUDED), "encoder", *extension))
        need("rights_hold_manifest_sha256" in obj and "copy_screen" in obj
             and isinstance(obj["copy_screen"], dict) and obj["copy_screen"].get("mode") == "hash_geometry")
        need(obj["encoder"] == ONNX_ENCODER)
    else:
        keys(obj, (*FIELDS, *extension))
    # A reported pin binds the receipt to the declared input; it is not an
    # attestation of rights and cannot prove the caller used the latest file.
    need("rights_hold_manifest_sha256" not in obj or sha(obj["rights_hold_manifest_sha256"]))
    need("context_copy_screen" not in obj or "copy_screen" in obj)
    need(obj["schema"] == (ONNX_SCHEMA if onnx else SCHEMA) and obj["status"] == "abstain" and obj["usage"] == USAGE
         and (onnx or obj["pretraining_overlap"] == "unknown_not_certified")
         and obj["origin"] in ("known_bytes_provenance_missing", "known_bytes_source_groups_excluded",
                              "unknown_not_certified")
         and obj["view_rule"] in ("whole_only", "whole_and_manual_crop_equal_weight")
         and sha(obj["registry_sha256"]) and sha(obj["boxes_sha256"]))
    for flag in ("model_eligible", "training_performed", "scientific_validation",
                 "independence_certified", "unknown_rejection_validated"):
        if not onnx or flag not in SINGLE_EXCLUDED:
            need(obj[flag] is False)
    for flag in ("confidence", "supported_taxonomic_rank", "identified_taxon"):
        if not onnx or flag not in SINGLE_EXCLUDED:
            need(obj[flag] is None)
    if not onnx:
        keys(obj["encoders"], ("dinov2_frozen", "bioclip_frozen"))
        for model, name in (("dinov2_frozen", "facebook/dinov2-small"), ("bioclip_frozen", "imageomics/bioclip")):
            encoder = obj["encoders"][model]
            expected = ("name", "revision", "weights_sha256", "config_sha256")
            keys(encoder, expected if model == "dinov2_frozen" else (*expected, "weights_bytes",
                                                                   "torch_version", "openclip_version", "torchvision_version"))
            need(encoder["name"] == name and isinstance(encoder["revision"], str)
                 and re.fullmatch(r"[0-9a-f]{40}", encoder["revision"]) is not None
                 and sha(encoder["weights_sha256"]) and sha(encoder["config_sha256"]))
            if model == "bioclip_frozen":
                need(type(encoder["weights_bytes"]) is int and encoder["weights_bytes"] > 0
                     and all(isinstance(encoder[k], str) and bool(encoder[k])
                             for k in ("torch_version", "openclip_version", "torchvision_version")))
    counts = ("reviewed_gallery_assets", "excluded_gallery_assets", "supported_target_taxa",
              "control_reference_assets", "candidate_reference_assets")
    need(all(type(obj[x]) is int and 0 <= obj[x] <= 512 for x in counts))
    n = obj["supported_target_taxa"]
    controls = obj["control_reference_assets"]
    available = obj["reviewed_gallery_assets"] - obj["excluded_gallery_assets"]
    selected = obj["candidate_reference_assets"]
    minimum = 2*n + controls
    need(n <= 3 and obj["control_missing"] is (controls == 0)
         and 0 <= selected <= available and minimum <= available)
    context_blocked = False
    if "context_copy_screen" in obj:
        cs = obj["context_copy_screen"]
        need(isinstance(cs, dict) and isinstance(obj["copy_screen"], dict)
             and cs.get("mode") == obj["copy_screen"].get("mode") == "hash_geometry")
        need(type(cs.get("compared_reference_assets")) is int)
        expected_selected = 0 if cs.get("status") == "review_required" else cs["compared_reference_assets"]
        context_blocked = validate_copy_screen(cs, expected_selected, 0, 128)
        if context_blocked:
            need(selected == 0)
    gallery_blocked = (validate_copy_screen(obj["copy_screen"], selected, minimum, available, context_blocked)
                       if "copy_screen" in obj else False)
    blocked = context_blocked or gallery_blocked
    if not blocked:
        need(minimum <= selected)
    enough = n >= 2 and not blocked
    need(obj["reason"] == ("digital_copy_candidate_review_required" if blocked else
                           ("unvalidated_nominal_suggestions" if onnx and controls else "unknown_rejection_not_validated")
                           if enough else "insufficient_gallery_support"))
    if obj["origin"] == "known_bytes_provenance_missing":
        need(n == controls == obj["candidate_reference_assets"] == 0
             and obj["excluded_gallery_assets"] == obj["reviewed_gallery_assets"])
    if not onnx:
        keys(obj["candidates"], ("dinov2_frozen", "bioclip_frozen"))
    lists = []
    for candidates in ([obj["candidates"]] if onnx else
                       [obj["candidates"][model] for model in ("dinov2_frozen", "bioclip_frozen")]):
        need(isinstance(candidates, list) and len(candidates) <= n + bool(controls)
             and bool(candidates) is enough)
        names = []
        for item in candidates:
            keys(item, ("taxon_name", "rank", "role"))
            name = item["taxon_name"]
            need(isinstance(name, str) and name in NAMES and name not in names
                 and item["rank"] == "species"
                 and item["role"] == ("control_distractor" if name == CONTROL else "target_nominal")
                 and (name != CONTROL or controls > 0))
            names.append(name)
        lists.append(names)
    if onnx:
        need(len(set(lists[0]) - {CONTROL}) <= n)
        return sorted(lists[0])
    a, b = lists
    union = set(a) | set(b)
    need(len(a) == len(b) and len(union - {CONTROL}) <= n)
    expected = {"status": ("not_applicable" if not enough else
                           "top_nominal_same" if a[0] == b[0] else "top_nominal_different"),
                "shared_nominal_candidates_count": len(set(a) & set(b)) if enough else None}
    keys(obj["agreement"], expected)
    need(obj["agreement"] == expected
         and (obj["agreement"]["shared_nominal_candidates_count"] is None
              or type(obj["agreement"]["shared_nominal_candidates_count"]) is int))
    return sorted(union)


def complete_page(knowledge, ledger, ledger_pin, corpus_pin, name):
    target = NAMES[name]
    out = c.query(knowledge, ledger, ledger_pin, target, limit=c.MAX_LIMIT, offset=0)
    return _validated_page(out, ledger_pin, corpus_pin, name)


def _validated_page(out, ledger_pin, corpus_pin, name):
    target = NAMES[name]
    provenance = out["authority_provenance"]
    page = out["pagination"]
    records = out["records"]
    need(out["schema"] == c.SCHEMA and out["documentary_only"] is True
         and out["scientific_validation"] is False
         and provenance["accepted_name"] == name and provenance["accepted_aphia_id"] == target
         and provenance["rank"] == "species" and provenance["ledger_sha256"] == ledger_pin
         and out["corpus"]["ordered_names_and_bytes_sha256"] == corpus_pin
         and page["limit"] == c.MAX_LIMIT and page["offset"] == 0
         and type(page["total_matches"]) is int and 0 <= page["total_matches"] <= c.MAX_LIMIT
         and page["total_matches"] == page["returned"] == len(records)
         and page["next_offset"] is None)
    return provenance, records


def documentary_context(name, provenance, records):
    grouped = {key: [] for key in CHARACTERS}
    for record in records:
        fact = record["fact"]
        if (fact["character_id"] not in grouped or fact["observation"] not in OBSERVATIONS
                or fact["operator"] != "equals" or fact["unit"] != "categorical"
                or not isinstance(fact["value"], str) or not fact["value"].strip()):
            continue
        # Preserve the source record verbatim. Legacy absence of the flag is
        # not an affirmative inference-eligibility claim.
        need(fact["taxon"] == name and fact.get("inference_eligible") is not False)
        grouped[fact["character_id"]].append({**record,
            "source_inference_eligibility": ("explicit_true" if fact.get("inference_eligible") is True
                                             else "unspecified_legacy")})
    return {"taxon_name": name, "accepted_aphia_id": NAMES[name],
            "role": "control_distractor" if name == CONTROL else "target_nominal",
            "authority_provenance": provenance, "characters": [
                {"character_id": key, "observed_in_query_photo": None,
                 "evidence_status": "source_specific_documentary" if grouped[key] else "not_retrieved_unknown",
                 "records": grouped[key]} for key in CHARACTERS]}


def run(root, filename, query_pin, knowledge, ledger, ledger_pin, corpus_pin):
    obj = private_query(root, filename, query_pin)
    return _build_context(obj, query_pin, knowledge, ledger, ledger_pin, corpus_pin)


def from_receipt_bytes(raw, query_pin, knowledge, ledger, ledger_pin, corpus_pin):
    """Consume the actual dual-query receipt in memory, with the same strict checks."""
    need(type(raw) is bytes and 0 < len(raw) <= MAX_QUERY and sha(query_pin)
         and hashlib.sha256(raw).hexdigest() == query_pin)
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_constant)
    return _build_context(obj, query_pin, knowledge, ledger, ledger_pin, corpus_pin)


def from_onnx_receipt_bytes(raw, query_pin, knowledge, ledger, ledger_pin, corpus_pin):
    """Explicit single-backend path; never fabricate a second encoder list."""
    need(type(raw) is bytes and 0 < len(raw) <= MAX_QUERY and sha(query_pin)
         and hashlib.sha256(raw).hexdigest() == query_pin)
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique, parse_constant=_invalid_constant)
    return _build_context(obj, query_pin, knowledge, ledger, ledger_pin, corpus_pin, onnx=True)


def _build_context(obj, query_pin, knowledge, ledger, ledger_pin, corpus_pin, *, onnx=False):
    need(sha(ledger_pin) and sha(corpus_pin))
    names = nominal_names(obj, onnx=onnx)
    # Even an empty abstention checks the pins with a documentary query.
    # A shared read does not share or relax any candidate's identity rules.
    queried = names or ["Acanthurus bahianus"]
    pages = c.query_many(knowledge, ledger, ledger_pin, [NAMES[name] for name in queried],
                         limit=c.MAX_LIMIT, offset=0)
    result = []
    for name in queried:
        provenance, rows = _validated_page(pages[NAMES[name]], ledger_pin, corpus_pin, name)
        if names:
            result.append(documentary_context(name, provenance, rows))
    return {"schema": "finder-source-photo-candidate-context-onnx-v1" if onnx else "finder-source-photo-candidate-context-v1", "status": "abstain",
            "usage": USAGE, "documentary_only": True, "inference_eligible": False,
            "model_eligible": False, "scientific_validation": False, "training_performed": False,
            "independence_certified": False, "unknown_rejection_validated": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            ("onnx_query_sha256" if onnx else "dual_query_sha256"): query_pin,
            "ledger_sha256": ledger_pin, "corpus_sha256": corpus_pin,
            **({"rights_hold_manifest_sha256": obj["rights_hold_manifest_sha256"]}
               if "rights_hold_manifest_sha256" in obj else {}),
            ("onnx_query_reason" if onnx else "dual_query_reason"): obj["reason"],
            "copy_screen_status": obj["copy_screen"]["status"] if "copy_screen" in obj else "legacy_not_reported",
            **({"context_copy_screen_status":obj["context_copy_screen"]["status"]}
               if "context_copy_screen" in obj else {}),
            "candidates": result,
            "limitations": [("Alphabetical single-encoder nominal candidates, no comparison or species identification."
                             if onnx else "Alphabetical union of nominal candidate lists, never an identification or ranking."),
                            "Facts are source-specific documentary statements, not observations of the query photo.",
                            "No retrieved evidence means unknown, never biological absence.",
                            "Legacy missing inference-eligible flag is not evidence of affirmative eligibility.",
                            "No photo was read, no character scored and no unknown-species rejection validated."]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("dual-query", "dual-query-sha256", "ledger-sha256", "corpus-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--knowledge", type=Path, required=True)
    parser.add_argument("--species-ledger", type=Path, required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.dual_query, a.dual_query_sha256, a.knowledge,
                     a.species_ledger, a.ledger_sha256, a.corpus_sha256)
    except (ValueError, TypeError, OSError, KeyError, UnicodeError, RecursionError, OverflowError):
        print("Candidate context blocked: invalid or mismatched local documentary inputs.", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
