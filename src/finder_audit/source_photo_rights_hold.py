"""Offline append-only rights hold: new filtered boxes, unchanged historical registry."""
import argparse
from collections import Counter, defaultdict, deque
import json
from pathlib import Path
import sys

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import source_photo_provenance_leads as leads

SCHEMA = "finder-source-photo-rights-hold-v1"
RESULT_SCHEMA = "finder-source-photo-rights-hold-result-v1"
MAX_HOLDS = 512
MAX_JSON = 16 * 1024 * 1024
REASONS = ("conflicting_license", "withdrawn_or_uncertain", "other_rights_hold")


def read_holds(raw, registry_pin, registry_rows):
    obj = h._json(raw, "rights hold manifest")
    r.keys(obj, ("schema", "usage", "registry_sha256", "holds"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE or obj["registry_sha256"] != registry_pin
            or not isinstance(obj["holds"], list) or len(obj["holds"]) > MAX_HOLDS):
        r.fail("Invalid bounded rights hold manifest")
    by_id = {row["record_id"]: row for row in registry_rows}
    selected = {}
    for hold in obj["holds"]:
        r.keys(hold, ("record_id", "original_sha256", "reason", "evidence_urls", "note"))
        token = v._name(hold["record_id"])
        evidence = hold["evidence_urls"]
        if (token not in by_id or token in selected or hold["original_sha256"] != by_id[token]["sha256"]
                or hold["reason"] not in REASONS or not r.text(hold["note"], 1000)
                or not isinstance(evidence, list) or not 1 <= len(evidence) <= 8
                or any(not r.https(url) for url in evidence) or len(set(evidence)) != len(evidence)):
            r.fail("Invalid or conflicting rights hold declaration")
        selected[token] = hold["reason"]
    return selected


def linked_digital_tokens(rows, held):
    # Exact digital identity only, not photographer/capture/site/video guesses.
    by_key = defaultdict(set)
    links = {}
    for row in rows:
        token = row["record_id"]
        keys = [("sha", row["sha256"]), r.locator(row)]
        # A recognized iNaturalist photo ID identifies the same source asset
        # across CDN sizes. Observation ID, credit and capture are broader
        # than one photo and do not propagate an asset-level rights hold.
        for pid in {leads.photo_id(row.get("asset_url")), leads.photo_id(row.get("source_page"))} - {None}:
            keys.append(("inat_photo", pid))
        if row["duplicate_group"] is not None:
            keys.append(("declared_duplicate", row["duplicate_group"]))
        links[token] = keys
        for key in keys:
            by_key[key].add(token)
    pending = deque(held)
    reached, used = set(held), set()
    while pending:
        token = pending.popleft()
        for key in links[token]:
            if key in used:
                continue
            used.add(key)
            for other in by_key[key] - reached:
                reached.add(other)
                pending.append(other)
    return reached


def require_all_linked_gallery_held(rows, held, boxed):
    # Refuse silently leaving a known same-asset gallery representative when
    # the explicit hold mentions only a duplicate or quarantined alias.
    if (linked_digital_tokens(rows, held) & boxed) - set(held):
        r.fail("Explicit hold required for linked digital gallery aliases")


def run(root, registry, registry_pin, boxes_file, boxes_pin, hold_file, hold_pin, output, usage):
    ancillary = [registry, boxes_file, hold_file, output]
    if usage != r.USAGE or len(set(ancillary)) != 4:
        r.fail("Explicit development usage and distinct basenames required")
    with v._root_fd(root) as fd:
        for name in ancillary:
            v._name(name)
        if v._exists_at(fd, output):
            r.fail("Filtered boxes output already exists")
        obj, gallery, boxes, _ = s.reviewed_gallery(
            fd, registry, registry_pin, boxes_file, boxes_pin, ancillary,
            hold_file, hold_pin, allow_held_boxes=True)
        raw = v._private_read(fd, hold_file, MAX_JSON, "rights hold manifest")
        v._pin(raw, hold_pin, "rights hold manifest")
        held = read_holds(raw, registry_pin, obj["rows"])
        require_all_linked_gallery_held(obj["rows"], held, set(boxes))
        # Exact pin recheck ensures the parsed manifest is the same snapshot
        # just validated by reviewed_gallery; no unrelated field is changed.
        raw = v._private_read(fd, boxes_file, d.MAX_MANIFEST, "source box manifest")
        v._pin(raw, boxes_pin, "source box manifest")
        manifest = h._json(raw, "source box manifest")
        manifest["rows"] = [row for row in manifest["rows"] if row["record_id"] not in held]
        result_bytes = (h._canonical(manifest)+"\n").encode("utf-8")
        if len(result_bytes) > d.MAX_MANIFEST:
            r.fail("Filtered box manifest exceeds bound")
        r.output_file(fd, output, result_bytes)
    removed = len(gallery)-len(manifest["rows"])
    return {"schema": RESULT_SCHEMA, "usage": r.USAGE, "status": "development_only_rights_hold_applied",
            "registry_sha256": registry_pin, "input_boxes_sha256": boxes_pin,
            "hold_manifest_sha256": hold_pin, "filtered_boxes_sha256": h._digest(result_bytes),
            "registry_records": len(obj["rows"]), "held_records": len(held),
            "box_rows_before": len(gallery), "box_rows_removed": removed,
            "box_rows_after": len(manifest["rows"]), "held_non_gallery_records": len(held)-removed,
            "hold_reason_counts": dict(Counter(held.values())), "registry_unchanged": True,
            "rights_authority_certified": False, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid development rights hold arguments")


def main(argv=None):
    p = Parser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256", "output"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.holds, a.holds_sha256, a.output, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, Warning):
        print("Rights hold blocked: invalid or conflicting private inputs, pins, or output.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
