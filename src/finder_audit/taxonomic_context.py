"""Read-only, offline documentary lookup of exact accepted species; not inference."""
import argparse
from collections import defaultdict
from datetime import date
import hashlib
import json
import os
from pathlib import Path
import re
import stat

from .taxonomic_reconcile import (MAX_LEDGER, HEX64, SPECIES_LEDGER_AUTHORITY,
                                  _load, _unique, _invalid_constant, _ledger_citation,
                                  _worms_name_source, _worms_lineage_source)


SCHEMA = "finder-taxonomic-context-v1"
MAX_FILES = 2048
MAX_FILE = 8 * 1024 * 1024
MAX_TOTAL = 256 * 1024 * 1024
MAX_ROWS = 200_000
MAX_LINE = 64 * 1024
MAX_LIMIT = 200
MAX_TARGETS = 8
OBSERVATIONS = ("lateral", "extended_lateral", "calibrated_lateral",
                "macro_lateral", "specimen_exam", "laboratory_larva")
KEY_STEM = re.compile(r"(KEY-[0-9]+)(?:-.+)?\Z")
FACT_STEM = re.compile(r"(?:KEY|SUP)-[A-Za-z0-9_-]+\Z")


class ContextError(ValueError):
    """Path-free failure for invalid or untrusted documentary input."""


def _need(condition, message):
    if not condition:
        raise ContextError(message)


def _id(value):
    return type(value) is int and 0 < value < 10**12


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _ledger_many(path, digest, targets):
    """Validate one exact authority snapshot for every requested species."""
    _need(isinstance(digest, str) and HEX64.fullmatch(digest), "Exact ledger SHA-256 required")
    payload, actual = _load(path, MAX_LEDGER, digest)
    _need(payload.get("schema_version") == "1.0"
          and payload.get("authority") == SPECIES_LEDGER_AUTHORITY, "WoRMS species ledger required")
    snapshot = payload.get("retrieved_on")
    _need(isinstance(snapshot, str) and date.fromisoformat(snapshot).isoformat() == snapshot,
          "Invalid authority snapshot")
    _need(payload.get("citation") == _ledger_citation(snapshot),
          "Invalid WoRMS ledger citation")
    nodes = payload.get("nodes_by_aphia_id")
    mappings = payload.get("species_mappings")
    _need(isinstance(nodes, dict) and isinstance(mappings, list)
          and len(mappings) <= MAX_ROWS, "Invalid species ledger")
    names = {}
    for target in targets:
        node = nodes.get(str(target))
        _need(_id(target) and isinstance(node, dict) and node.get("rank") == "species"
              and _text(node.get("name")), "Requested accepted species ID not found")
        names[target] = node["name"]
    index = defaultdict(list)
    target_names = {target: {name} for target, name in names.items()}
    verified = set()
    for rec in mappings:
        _need(isinstance(rec, dict) and _text(rec.get("report"))
              and _text(rec.get("name_in_source")) and _text(rec.get("status"))
              and _id(rec.get("accepted_aphia_id")) and _id(rec.get("aphia_id_in_source")),
              "Invalid source mappings")
        accepted_id = rec["accepted_aphia_id"]
        source_id = rec["aphia_id_in_source"]
        accepted_node = nodes.get(str(accepted_id))
        _need(isinstance(accepted_node, dict) and accepted_node.get("rank") == "species"
              and _text(accepted_node.get("name")) and accepted_node["name"] == rec.get("accepted_name")
              and _worms_name_source(rec.get("name_source"), source_id)
              and _worms_lineage_source(rec.get("source"), accepted_id),
              "Invalid WoRMS nominal mapping provenance")
        if rec["status"] == "accepted":
            _need(source_id == accepted_id and rec["name_in_source"] == rec["accepted_name"],
                  "Accepted mapping is not an exact identity")
        index[(rec["report"], rec["name_in_source"])].append(rec)
        if accepted_id in names:
            name = names[accepted_id]
            _need(rec.get("accepted_name") == name, "Contradictory target accepted name")
            target_names[accepted_id].add(rec["name_in_source"])
            if (rec["status"] == "accepted" and source_id == accepted_id
                    and rec["name_in_source"] == name):
                verified.add(accepted_id)
    _need(verified == set(targets), "No direct accepted-name verification for requested species")
    provenances = {target: {"authority": payload["authority"], "snapshot": snapshot,
                   "citation": payload["citation"], "ledger_sha256": actual,
                   "license": payload.get("license"), "accepted_aphia_id": target,
                   "accepted_name": name, "rank": "species"}
                   for target, name in names.items()}
    return provenances, index, target_names


def _ledger(path, digest, target):
    provenances, index, names = _ledger_many(path, digest, (target,))
    return provenances[target], index, names[target]


def _report(stem, index, name):
    # KEY files conventionally append a source suffix after their numeric ID;
    # SUP files must match the ledger report ID literally. Never substring-match
    # a taxon or reuse a mapping from another report.
    exact = index.get((stem, name), [])
    match = KEY_STEM.fullmatch(stem)
    base = match.group(1) if match else stem
    if base != stem:
        base_records = index.get((base, name), [])
        if exact and base_records:
            return None, []
        if not exact:
            return base, base_records
    return stem, exact


def _license_allowed(value):
    # Scope of the declared factual record, not an independent rights audit.
    # A recognized permissive license must be stated at the start (or a known
    # institutional prefix). Reject explicit CC share-alike combinations.
    if not _text(value):
        return False
    normalized = re.sub(r"[-_]+", " ", value.casefold())
    # Reject explicit restrictive variants anywhere in the declaration, even
    # if another permissive declaration precedes them. Normalise separators
    # (including Unicode punctuation) and detect compact/hyphenated CC tokens.
    restriction = re.sub(r"[^a-z0-9]+", " ", value.casefold())
    if (re.search(r"\b(?:cc\s*)?by\s*(?:nc|nd|sa)(?:\s*(?:nc|nd|sa))*"
                  r"(?=\b|[0-9])", restriction)
            or re.search(r"\b(?:non\s*commercial|no\s*derivatives?|"
                         r"no\s*derivs?|share\s*alike)\b", restriction)
            or re.search(r"\b(?:nc|nd|sa)\b", restriction)):
        return False
    return bool(re.match(r"^(?:cc\s*0\b|cc\s*by(?:\s|[0-9]|$)"
                         r"|public domain\b|pd\b|domínio público\b|no copyright\b"
                         r"|plazi cc0\b|us (?:federal )?government work, public domain\b"
                         r"|(?:© ministry of fisheries 2011; mpi cc by 4\.0"
                         r"|crown copyright [– ]+fisheries nz; cc by 4\.0))",
                         normalized))


def _validate_fact(row):
    _need(isinstance(row, dict) and row.get("schema_version") == "1.0"
          and all(_text(row.get(k)) for k in ("taxon", "taxon_source", "character_id",
                 "unit", "observation", "scope", "evidence_kind", "status", "operator"))
          and isinstance(row.get("source"), dict)
          and all(_text(row["source"].get(k)) for k in ("url", "locator", "license"))
          and type(row.get("inference_eligible", True)) is bool,
          "Invalid documentary fact")
    operator = row["operator"]
    _need((operator == "interval" and "min" in row and "max" in row and "value" not in row)
          or (operator in {"equals", "gte", "lt"} and "value" in row
              and "min" not in row and "max" not in row), "Invalid documentary operator")


def _files(root):
    root = Path(root)
    _need(root.name == "knowledge" and root.resolve().name == "knowledge"
          and not root.is_symlink() and root.is_dir()
          and not any(p in {"historical", "rank-evidence", "knowledge-cc-by-sa"}
                      for p in root.resolve().parts), "Explicit knowledge directory required")
    files = sorted(root.glob("*.jsonl"), key=lambda p: p.name)
    _need(0 < len(files) <= MAX_FILES, "Knowledge file count out of bounds")
    for path in files:
        info = path.lstat()
        _need(FACT_STEM.fullmatch(path.stem) and stat.S_ISREG(info.st_mode)
              and not path.is_symlink() and info.st_nlink == 1 and 0 < info.st_size <= MAX_FILE,
              "Unexpected file in knowledge directory")
    return files


def query_many(knowledge, species_ledger, ledger_sha256, accepted_aphia_ids, *,
               character_id=None, modality=None, limit=50, offset=0):
    """Bounded documentary pages from one exact ledger and one corpus scan.

    Every returned target retains independent exclusion counts, identity rules,
    and pagination. No rank expansion, shared candidate score, or merged facts.
    """
    _need(isinstance(accepted_aphia_ids, (tuple, list))
          and 1 <= len(accepted_aphia_ids) <= MAX_TARGETS
          and all(_id(target) for target in accepted_aphia_ids)
          and len(set(accepted_aphia_ids)) == len(accepted_aphia_ids),
          "Invalid bounded list of unique accepted species IDs")
    targets = tuple(accepted_aphia_ids)
    _need(type(limit) is int and 1 <= limit <= MAX_LIMIT
          and type(offset) is int and 0 <= offset <= MAX_ROWS, "Invalid pagination")
    _need(character_id is None or (_text(character_id) and len(character_id) <= 160),
          "Invalid exact character ID")
    _need(modality is None or modality in OBSERVATIONS, "Unsupported observation modality")
    provenances, index, target_names = _ledger_many(species_ledger, ledger_sha256, targets)
    by_name = defaultdict(list)
    for target in targets:
        for name in target_names[target]:
            by_name[name].append(target)
    selected = {target: [] for target in targets}
    excluded = {target: {"explicitly_ineligible": 0, "identity_not_exact": 0,
                         "rank_or_scope_unresolved": 0, "license_not_supported": 0}
                for target in targets}
    totals = {target: 0 for target in targets}
    rows = bytes_read = 0
    files = _files(knowledge)
    corpus = hashlib.sha256()
    for path in files:
        # Same bounded, no-follow regular file read; all pages share these
        # exact opened bytes, rather than separately reopening each candidate.
        _need(hasattr(os, "O_NOFOLLOW"), "No-follow local file reads unavailable")
        with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as stream:
            before = os.fstat(stream.fileno())
            _need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                  and 0 < before.st_size <= MAX_FILE, "Unexpected opened knowledge file")
            data = stream.read(MAX_FILE + 1)
            after = os.fstat(stream.fileno())
        _need(0 < len(data) <= MAX_FILE and len(data) == before.st_size == after.st_size
              and before.st_mtime_ns == after.st_mtime_ns, "Knowledge file changed or exceeds bound")
        bytes_read += len(data)
        _need(bytes_read <= MAX_TOTAL, "Total knowledge byte bound exceeded")
        file_digest = hashlib.sha256(data).hexdigest()
        corpus.update(path.name.encode("ascii") + b"\0" + bytes.fromhex(file_digest))
        for number, line in enumerate(data.splitlines(), 1):
            rows += 1
            _need(rows <= MAX_ROWS and 0 < len(line) <= MAX_LINE, "Knowledge row bound exceeded")
            row = json.loads(line.decode("utf-8"), object_pairs_hook=_unique,
                             parse_constant=_invalid_constant)
            _need(isinstance(row, dict) and _text(row.get("taxon")), "Invalid fact identity")
            matching_targets = by_name.get(row["taxon"])
            if (not matching_targets
                    or (character_id is not None and row.get("character_id") != character_id)
                    or (modality is not None and row.get("observation") != modality)):
                continue
            _validate_fact(row)
            # Aliases may mention multiple target identities: classify the
            # row independently for every affected target, not by a union
            # of names or any candidate's accepted identity.
            for target in matching_targets:
                if row.get("inference_eligible") is False:
                    excluded[target]["explicitly_ineligible"] += 1
                    continue
                if (row.get("rank", "species") != "species"
                        or row.get("taxon_rank", "species") != "species"
                        or row.get("taxon_rank_claim", "species_as_published") != "species_as_published"):
                    excluded[target]["rank_or_scope_unresolved"] += 1
                    continue
                _, matches = _report(path.stem, index, row["taxon"])
                if (len(matches) != 1 or matches[0].get("status") != "accepted"
                        or matches[0].get("accepted_aphia_id") != target
                        or matches[0].get("aphia_id_in_source") != target
                        or row["taxon"] != provenances[target]["accepted_name"]):
                    excluded[target]["identity_not_exact"] += 1
                    continue
                if not _license_allowed(row["source"]["license"]):
                    excluded[target]["license_not_supported"] += 1
                    continue
                if offset <= totals[target] < offset + limit:
                    selected[target].append({"corpus_file": path.name, "line": number,
                                             "file_sha256": file_digest,
                                             "identity_mapping": matches[0], "fact": row})
                totals[target] += 1
    digest = corpus.hexdigest()
    results = {}
    for target in targets:
        total, records = totals[target], selected[target]
        results[target] = {"schema": SCHEMA, "authority_provenance": provenances[target],
            "query": {"character_id": character_id, "modality": modality},
            "pagination": {"limit": limit, "offset": offset, "total_matches": total,
                           "returned": len(records),
                           "next_offset": offset + len(records) if offset + len(records) < total else None},
            "corpus": {"files_scanned": len(files), "rows_scanned": rows,
                       "ordered_names_and_bytes_sha256": digest},
            "excluded": excluded[target], "records": records,
            "documentary_only": True, "scientific_validation": False,
            "limitations": ["No inference, ranking or taxonomic reidentification.",
                            "Unobserved or unavailable characters are not absent.",
                            "Source names, operators, units and scopes are preserved; no intervals merged.",
                            "Accepted name mapping checks nominal identity for that report, not vouchers.",
                            "Declared permissive rights are not an independent license audit.",
                            "Missing inference_eligible flag is not an affirmation of eligibility."]}
    return results


def query(knowledge, species_ledger, ledger_sha256, accepted_aphia_id, *,
          character_id=None, modality=None, limit=50, offset=0):
    """Return a bounded page of exact documentary records; never score a fish."""
    return query_many(knowledge, species_ledger, ledger_sha256, (accepted_aphia_id,),
                      character_id=character_id, modality=modality, limit=limit,
                      offset=offset)[accepted_aphia_id]


def add_arguments(parser):
    parser.add_argument("--knowledge", required=True, type=Path)
    parser.add_argument("--species-ledger", required=True, type=Path)
    parser.add_argument("--ledger-sha256", required=True)
    parser.add_argument("--accepted-aphia-id", required=True, type=int)
    parser.add_argument("--character-id")
    parser.add_argument("--modality", choices=OBSERVATIONS)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)


def run_cli(parser, args):
    try:
        result = query(args.knowledge, args.species_ledger, args.ledger_sha256,
                       args.accepted_aphia_id, character_id=args.character_id,
                       modality=args.modality, limit=args.limit, offset=args.offset)
    except (ValueError, TypeError, KeyError, OSError, UnicodeError, RecursionError, OverflowError):
        parser.exit(2, "Documentary context blocked: invalid or mismatched local input.\n")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, allow_nan=False))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    add_arguments(parser)
    run_cli(parser, parser.parse_args(argv))


if __name__ == "__main__":
    main()
