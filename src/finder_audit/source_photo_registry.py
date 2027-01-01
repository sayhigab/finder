"""Private incremental development-only source-photo intake; no splits or scoring."""
import argparse
from collections import Counter, defaultdict, deque
import io
import json
import os
from pathlib import Path
import re
import secrets
import sys
from urllib.parse import urlsplit
import warnings

from PIL import Image

from . import naso_field_head as h
from . import naso_field_views as v

BATCH = "finder-source-photo-batch-v1"
REGISTRY = "finder-source-photo-registry-v1"
USAGE = "development_only_not_independent"
MAX_ROWS = 4096
MAX_JSON = 16 * 1024 * 1024
LICENSES = {f"CC-BY-{ver}": f"https://creativecommons.org/licenses/by/{ver}/"
            for ver in ("2.0", "2.5", "3.0", "4.0")}
LICENSES.update({"CC0-1.0": "https://creativecommons.org/publicdomain/zero/1.0/",
                 "PDM-1.0": "https://creativecommons.org/publicdomain/mark/1.0/",
                 "PD": None})
UNLINKED_CONTEXT = "natural_underwater_unlinked_context"
CONTEXT_MODALITIES = frozenset(("natural_underwater_school_context", UNLINKED_CONTEXT))
MODALITIES = ("natural_underwater", "natural_underwater_school_context", UNLINKED_CONTEXT,
              "controlled_preserved", "controlled_fresh",
              "controlled_live", "landed", "unknown")
FIELDS = ("record_id", "file", "sha256", "bytes", "source_page", "asset_url",
          "document_url", "document_sha256", "document_page", "panel",
          "photo_credit", "license", "license_url", "license_evidence", "rights_evidence_url",
          "rights_state", "taxon", "modality", "source_event", "voucher",
          "capture_group", "duplicate_group", "reviews")


def fail(message):
    raise h.NasoFieldError(message)


def keys(obj, fields):
    if not isinstance(obj, dict) or set(obj) != set(fields):
        fail("Invalid registry schema")


def text(value, limit=2000):
    return (isinstance(value, str) and 0 < len(value) <= limit
            and value == value.strip() and value.isprintable())


def https(value):
    if not text(value, 2048):
        return False
    u = urlsplit(value)
    return u.scheme == "https" and bool(u.hostname) and u.username is None and u.password is None


def check_row(row):
    keys(row, FIELDS)
    v._name(row["record_id"])
    v._name(row["file"])
    if (not h._sha(row["sha256"]) or type(row["bytes"]) is not int
            or not 0 < row["bytes"] <= h.MAX_IMAGE_BYTES or not https(row["source_page"])
            or row["modality"] not in MODALITIES
            or (row["photo_credit"] is not None and not text(row["photo_credit"]))
            or not text(row["license"], 100) or not text(row["license_evidence"])
            or row["rights_state"] not in ("verified_declared", "unknown", "conflict")
            or (row["license_url"] is not None and not https(row["license_url"]))
            or (row["rights_evidence_url"] is not None and not https(row["rights_evidence_url"]))):
        fail("Invalid source-photo declaration")
    direct = row["asset_url"] is not None
    if direct:
        if (not https(row["asset_url"])
                or any(row[k] is not None for k in ("document_url", "document_sha256", "document_page", "panel"))):
            fail("Direct-photo locator must be explicit and exclusive")
    elif (not https(row["document_url"]) or not h._sha(row["document_sha256"])
          or type(row["document_page"]) is not int or row["document_page"] <= 0
          or not text(row["panel"], 120)):
        fail("Article locator requires document pin, page and panel")
    for k in ("source_event", "voucher"):
        if row[k] is not None and not text(row[k]):
            fail("Unknown provenance must be null")
    for k in ("capture_group", "duplicate_group"):
        if row[k] is not None and not h._sha(row[k]):
            fail("Use private group HMAC or null, never invent a group")
    taxon = row["taxon"]
    keys(taxon, ("name", "rank", "reference", "basis"))
    if (taxon["rank"] not in ("species", "genus", "family", "unknown")
            or taxon["basis"] not in ("article_label", "museum_label", "community_label",
                                     "source_label_only", "unknown")
            or (taxon["reference"] is not None and not text(taxon["reference"], 300))):
        fail("Invalid source-stated taxon")
    if taxon["rank"] == "unknown":
        if taxon["name"] is not None or taxon["basis"] != "unknown":
            fail("Unknown taxon cannot be promoted")
    elif not text(taxon["name"], 200) or taxon["basis"] == "unknown":
        fail("Known stated rank needs an explicit source label")
    if taxon["rank"] == "species" and not re.fullmatch(r"[A-Z][a-z]+ [a-z][a-z-]+", taxon["name"]):
        fail("Species rank requires a binomial as stated, not a guessed name")
    if not isinstance(row["reviews"], list) or len(row["reviews"]) > 20:
        fail("Invalid visual review list")
    reviewers = set()
    for rev in row["reviews"]:
        review_fields = ("reviewer", "method", "observations", "unknowns")
        if isinstance(rev, dict) and "source_taxon_conflict" in rev:
            keys(rev, (*review_fields, "source_taxon_conflict"))
            if rev["source_taxon_conflict"] is not True:
                fail("Taxonomic conflict declaration must be literal true")
        else:
            keys(rev, review_fields)
        if (not text(rev["reviewer"], 120) or rev["reviewer"] in reviewers
                or rev["method"] not in ("human", "ai_assisted")
                or not text(rev["observations"], 4000)
                or not isinstance(rev["unknowns"], list) or len(rev["unknowns"]) > 100
                or not all(text(x, 300) for x in rev["unknowns"])):
            fail("Visual observations require explicit uncertainty list and unique reviewer")
        reviewers.add(rev["reviewer"])


def read_input(fd, filename, pin, schema):
    raw = v._private_read(fd, filename, MAX_JSON, "photo manifest")
    v._pin(raw, pin, "photo manifest")
    obj = h._json(raw, "photo manifest")
    expected = ("schema", "usage", "rows") if schema == BATCH else ("schema", "usage", "rows", "audit")
    keys(obj, expected)
    if obj["schema"] != schema or obj["usage"] != USAGE or not isinstance(obj["rows"], list):
        fail("Only explicit development-only manifests accepted")
    if not 1 <= len(obj["rows"]) <= MAX_ROWS:
        fail("Photo registry size out of bounds")
    for row in obj["rows"]:
        check_row(row)
    if len({row["record_id"] for row in obj["rows"]}) != len(obj["rows"]):
        fail("Repeated private record identifier")
    return obj


def image_info(raw):
    # Inspect bounded format and integrity, not the phenotype. No conversion.
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with Image.open(io.BytesIO(raw)) as im:
            if (im.format not in ("JPEG", "PNG", "TIFF") or getattr(im, "n_frames", 1) != 1
                    or not 0 < im.width * im.height <= h.MAX_IMAGE_PIXELS):
                fail("Unsupported or oversized photo")
            info = {"format": im.format, "width": im.width, "height": im.height}
            im.verify()
            return info


def locator(row):
    if row["asset_url"] is not None:
        return ("media", row["asset_url"])
    # Same exact document bytes and page/panel are the same source asset,
    # even if a mirror URL differs. No unsafe general URL normalization.
    return ("document", row["document_sha256"], row["document_page"], row["panel"])


def facts(row):
    # Taxonomic references can differ without a label disagreement. Keep all
    # declarations, compare only the stated name/rank, explicit rights & credit.
    return (row["taxon"]["name"], row["taxon"]["rank"], row["license"],
            row["license_url"], row["photo_credit"], row["modality"])


def source_taxon_conflicts(rows):
    """Append-only reviewer conflict declarations and their focal identity closure.

    Never infer a replacement name. A shared campaign/credit is not a shared
    individual. Missing markers are not declarations of taxonomic agreement.
    """
    direct = {row["record_id"] for row in rows
              if any(rev.get("source_taxon_conflict") is True for rev in row["reviews"])}
    if not direct:
        return direct, set()
    from . import source_photo_provenance_leads as leads
    links, by_key = {}, defaultdict(set)
    for row in rows:
        token = row["record_id"]
        keys_for_row = [("sha", row["sha256"]), locator(row)]
        # Recognized exact photo IDs from already-pinned metadata only;
        # never join an observation ID, fetch media, or guess an alias.
        for photo in {leads.photo_id(row["asset_url"]), leads.photo_id(row["source_page"])} - {None}:
            keys_for_row.append(("inat_photo", photo))
        for field in ("duplicate_group", "capture_group", "voucher"):
            if row[field] is not None:
                keys_for_row.append((field, row[field]))
        links[token] = keys_for_row
        for key in keys_for_row:
            by_key[key].add(token)
    reached, used, pending = set(direct), set(), deque(direct)
    while pending:
        for key in links[pending.popleft()]:
            if key in used:
                continue
            used.add(key)
            for token in by_key[key] - reached:
                reached.add(token)
                pending.append(token)
    return direct, reached - direct


def reject_source_taxon_conflict(rows, *pins):
    direct, linked = source_taxon_conflicts(rows)
    disputed = direct | linked
    if any(row["record_id"] in disputed and row["sha256"] in pins for row in rows):
        fail("Query matches an unresolved source taxon conflict")


def summarize(fd, rows, *, historical_inspections=None):
    # A current rights hold may preserve a historical format inspection.
    # The exact bytes are still hashed, but must not be opened as an image.
    # Only callers that have enforced a pinned hold and excluded its digital
    # identity closure from every current visual use may supply this map.
    historical_inspections = {} if historical_inspections is None else historical_inspections
    if not isinstance(historical_inspections, dict) or not set(historical_inspections) <= {x["record_id"] for x in rows}:
        fail("Invalid historical inspection scope")
    reasons, infos = defaultdict(set), {}
    for row in rows:
        token = row["record_id"]
        raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "source photo")
        if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
            fail("Original source-photo bytes mismatch")
        if (row["license"] not in LICENSES or LICENSES.get(row["license"]) != row["license_url"]):
            reasons[token].add("unsupported_or_mismatched_license")
        if row["rights_state"] != "verified_declared" or row["rights_evidence_url"] is None:
            reasons[token].add("rights_not_cleared")
        if row["photo_credit"] is None:
            reasons[token].add("credit_unknown")
        # Validate bytes/format only after rights declaration passes.
        if not reasons[token]:
            if token in historical_inspections:
                info = historical_inspections[token]
                if info is None:
                    reasons[token].add("unsupported_or_invalid_image")
                else:
                    keys(info, ("format", "width", "height"))
                    if (info["format"] not in ("JPEG", "PNG", "TIFF")
                            or type(info["width"]) is not int or type(info["height"]) is not int
                            or info["width"] <= 0 or info["height"] <= 0
                            or info["width"] * info["height"] > h.MAX_IMAGE_PIXELS):
                        fail("Malformed frozen historical format inspection")
                    infos[token] = info
            else:
                try:
                    infos[token] = image_info(raw)
                except (OSError, ValueError, RuntimeError, Warning, SyntaxError, Image.DecompressionBombError):
                    reasons[token].add("unsupported_or_invalid_image")
        if row["taxon"]["rank"] == "unknown":
            reasons[token].add("source_taxon_unknown")
    direct_conflicts, linked_conflicts = source_taxon_conflicts(rows)
    for token in direct_conflicts:
        reasons[token].add("review_source_taxon_conflict")
    for token in linked_conflicts:
        reasons[token].add("linked_source_taxon_conflict")
    # Transitive digital duplicates by exact bytes, exact source locator, and
    # explicit curator duplicate HMAC. A capture is not necessarily one photo.
    parent = list(range(len(rows)))
    seen = {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, row in enumerate(rows):
        links = [("sha", row["sha256"]), locator(row)]
        if row["duplicate_group"] is not None:
            links.append(("declared_duplicate", row["duplicate_group"]))
        for key in links:
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    groups = defaultdict(list)
    for i, row in enumerate(rows):
        groups[find(i)].append(row)
    # Same declared focal capture but contradictory source label is a
    # quarantine; unknown capture never becomes an independent singleton.
    captures = defaultdict(list)
    for row in rows:
        if row["capture_group"] is not None:
            captures[row["capture_group"]].append(row)
    for group in captures.values():
        if len({(x["taxon"]["name"], x["taxon"]["rank"]) for x in group}) > 1:
            for x in group:
                reasons[x["record_id"]].add("capture_label_conflict")
    vouchers = defaultdict(list)
    for row in rows:
        if row["voucher"] is not None:
            vouchers[row["voucher"]].append(row)
    for group in vouchers.values():
        declared = {x["capture_group"] for x in group if x["capture_group"] is not None}
        labels = {(x["taxon"]["name"], x["taxon"]["rank"]) for x in group}
        if len(declared) > 1 or len(labels) > 1:
            for x in group:
                reasons[x["record_id"]].add("voucher_capture_or_label_conflict")
    audit = {}
    for group in groups.values():
        same_locators = defaultdict(set)
        for row in group:
            same_locators[locator(row)].add(row["sha256"])
        if len({facts(x) for x in group}) > 1:
            for x in group:
                reasons[x["record_id"]].add("duplicate_metadata_conflict")
        if (len({x["capture_group"] for x in group if x["capture_group"] is not None}) > 1
                or len({x["voucher"] for x in group if x["voucher"] is not None}) > 1):
            for x in group:
                reasons[x["record_id"]].add("duplicate_focal_identity_conflict")
        if any(len(z) > 1 for z in same_locators.values()):
            for x in group:
                reasons[x["record_id"]].add("source_asset_bytes_conflict")
        # Risky duplicate bridge is preserved; do not count its mirror.
        if any(reasons[x["record_id"]] for x in group):
            for row in group:
                token = row["record_id"]
                if len(group) > 1:
                    reasons[token].add("duplicate_group_not_cleared")
                audit[token] = {"state": "quarantined", "reasons": sorted(reasons[token]),
                                "image": infos.get(token), "representative": None}
            continue
        representative = min(row["record_id"] for row in group)
        for row in group:
            token = row["record_id"]
            state = ("duplicate" if token != representative else
                     ("contextual_visual_reviewed" if row["reviews"] else "contextual_candidate")
                     if row["modality"] in CONTEXT_MODALITIES else
                     "dev_visual_reviewed" if row["reviews"] else "candidate")
            audit[token] = {"state": state, "reasons": [], "image": infos[token],
                            "representative": representative}
    return audit


def output_file(fd, name, data):
    temp = ".finder-intake-" + secrets.token_hex(16)
    created = False
    try:
        filefd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=fd)
        created = True
        with os.fdopen(filefd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
        os.fsync(fd)
    finally:
        if created:
            os.unlink(temp, dir_fd=fd)


def run(args):
    names = [args.batch, args.output]
    if (args.previous is None) != (args.previous_sha256 is None):
        fail("Previous registry and independent digest required together")
    if args.previous:
        names.append(args.previous)
    if len(set(names)) != len(names):
        fail("Distinct manifest basenames required")
    with v._root_fd(args.private_root) as fd:
        for name in names:
            v._name(name)
        if v._exists_at(fd, args.output):
            fail("Registry output already exists")
        batch = read_input(fd, args.batch, args.batch_sha256, BATCH)
        previous = read_input(fd, args.previous, args.previous_sha256, REGISTRY) if args.previous else None
        if previous:
            # Recheck the old snapshot against its existing local originals.
            # Do not trust edited dispositions or skip conflicting old rows.
            if set(names) & {x["file"] for x in previous["rows"]}:
                fail("Manifest and image basenames must be distinct")
            if h._canonical(summarize(fd, previous["rows"])) != h._canonical(previous["audit"]):
                fail("Previous registry audit differs from its originals")
        records = {row["record_id"]: row for row in previous["rows"]} if previous else {}
        for row in batch["rows"]:
            token = row["record_id"]
            if token in records:
                old = records[token]
                if (h._canonical({k: old[k] for k in FIELDS if k != "reviews"}) !=
                        h._canonical({k: row[k] for k in FIELDS if k != "reviews"})
                        or h._canonical(row["reviews"][:len(old["reviews"])]) != h._canonical(old["reviews"])):
                    fail("Existing source records are immutable; only append visual reviews")
            records[token] = row
        if len(records) > MAX_ROWS:
            fail("Registry size out of bounds")
        rows = [records[k] for k in sorted(records)]
        if set(names) & {row["file"] for row in rows}:
            fail("Manifest and image basenames must be distinct")
        audit = summarize(fd, rows)
        obj = {"schema": REGISTRY, "usage": USAGE, "rows": rows, "audit": audit}
        raw = (h._canonical(obj) + "\n").encode("utf-8")
        if len(raw) > MAX_JSON:
            fail("Registry output too large")
        output_file(fd, args.output, raw)
        if v._private_read(fd, args.output, MAX_JSON, "new registry") != raw:
            fail("Registry readback mismatch")
        active = [row for row in rows if audit[row["record_id"]]["state"] in
                  ("candidate", "dev_visual_reviewed")]
        contextual = [row for row in rows if audit[row["record_id"]]["state"] in
                      ("contextual_candidate", "contextual_visual_reviewed")]
        retained = active + contextual
        source_events = Counter(x["source_event"] for x in retained if x["source_event"] is not None)
        return {"registry_sha256": h._digest(raw), "records": len(rows),
                "states": dict(Counter(x["state"] for x in audit.values())),
                "quarantine_reasons": dict(Counter(r for x in audit.values() for r in x["reasons"])),
                "unique_candidate_or_reviewed_assets": len(active),
                "unique_contextual_assets": len(contextual),
                "unique_development_assets": len(retained),
                "declared_source_event_labels": len(source_events),
                "shared_source_event_labels": sum(n > 1 for n in source_events.values()),
                "assets_without_source_event": sum(x["source_event"] is None for x in retained),
                "known_focal_capture_groups": len({x["capture_group"] for x in active if x["capture_group"]}),
                "assets_without_capture_group": sum(x["capture_group"] is None for x in active)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for key in ("batch", "batch-sha256", "output"):
        p.add_argument("--" + key, required=True)
    p.add_argument("--previous")
    p.add_argument("--previous-sha256")
    args = p.parse_args(argv)
    try:
        result = run(args)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, KeyError, Warning):
        print("Source-photo registry blocked: invalid private schema, paths, pins or originals.", file=sys.stderr)
        return 2
    print(json.dumps({"schema": "finder-source-photo-aggregate-v1", "usage": USAGE, **result,
                      "model_eligible": False, "scientific_validation": False, "confidence": None,
                      "training_performed": False, "independence_certified": False,
                      "review_status": "externally_declared_not_authenticated"},
                     sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
