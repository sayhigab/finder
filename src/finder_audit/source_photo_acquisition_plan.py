"""Offline group-proxy acquisition priority from revalidated previews, never downloads."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_preview_gate as p

SCHEMA = "finder-source-photo-acquisition-plan-v1"
OUTPUT_SCHEMA = "finder-source-photo-acquisition-priority-v1"
RESULT_SCHEMA = "finder-source-photo-acquisition-plan-aggregate-v1"
RULE = "one_accepted_per_declared_group_original_area_desc_record_id_asc_v1"
ROLES = ("gallery", "challenge", "development")


def plan(raw, preview_pin, preview_rows):
    obj = h._json(raw, "predeclared acquisition plan")
    r.keys(obj, ("schema", "usage", "preview_manifest_sha256", "rows"))
    if (obj["schema"] != SCHEMA or obj["usage"] != r.USAGE or obj["preview_manifest_sha256"] != preview_pin
            or not isinstance(obj["rows"], list) or len(obj["rows"]) != len(preview_rows)):
        r.fail("Invalid bounded acquisition plan binding")
    expected = {row["record_id"] for row in preview_rows}
    by_id, groups = {}, {}
    for row in obj["rows"]:
        r.keys(row, ("record_id", "group_token", "role", "original_width", "original_height"))
        token = v._name(row["record_id"])
        group, role = row["group_token"], row["role"]
        w, height = row["original_width"], row["original_height"]
        if (token not in expected or token in by_id or not h._sha(group) or role not in ROLES
                or type(w) is not int or type(height) is not int or w <= 0 or height <= 0
                or w*height > h.MAX_IMAGE_PIXELS or groups.get(group, role) != role):
            r.fail("Invalid record, group role, or declared original dimensions")
        by_id[token] = row
        groups[group] = role
    if set(by_id) != expected:
        r.fail("Acquisition plan must cover every preview record exactly")
    return by_id, groups


def choose(by_id, accepted):
    candidates = sorted((by_id[row["record_id"]] for row in accepted),
                        key=lambda row: (-row["original_width"]*row["original_height"], row["record_id"]))
    selected, groups = [], set()
    for row in candidates:
        if row["group_token"] not in groups:
            groups.add(row["group_token"])
            selected.append({**row, "priority": len(selected)+1})
    return selected


def flags():
    return {**p.flags(), "group_proxy_only": True, "declared_dimensions_verified": False,
            "predeclaration_timing_authenticated": False, "acquisition_authorized": False}


def run(root, preview_file, preview_pin, selection_file, selection_pin, plan_file, plan_pin, output, usage):
    names = [preview_file, selection_file, plan_file, output]
    if usage != r.USAGE or len(set(names)) != 4:
        r.fail("Explicit development usage and distinct basenames required")
    with v._root_fd(root) as fd:
        for name in names:
            v._name(name)
        if v._exists_at(fd, output):
            r.fail("Acquisition priority output already exists")
        raw = v._private_read(fd, preview_file, p.MAX_JSON, "preview gate manifest")
        v._pin(raw, preview_pin, "preview gate manifest")
        preview_rows = p.manifest(raw)
        gate_schema = h._json(raw, "preview gate manifest")["schema"]
        if set(names) & {row["preview_file"] for row in preview_rows}:
            r.fail("Ancillary files must be distinct from preview assets")
        raw = v._private_read(fd, plan_file, p.MAX_JSON, "acquisition plan")
        v._pin(raw, plan_pin, "acquisition plan")
        by_id, groups = plan(raw, preview_pin, preview_rows)
        raw = v._private_read(fd, selection_file, p.MAX_JSON, "preview selection")
        v._pin(raw, selection_pin, "preview selection")
        supplied = h._json(raw, "preview selection")
        _, accepted = p.evaluate(fd, preview_rows)
        expected = p.selection_manifest(preview_pin, accepted,gate_schema)
        # Canonical serialized equality rejects extra/missing fields, altered
        # rows, order, flags and bool/int aliases, not merely matching IDs.
        if h._canonical(supplied) != h._canonical(expected):
            r.fail("Preview selection cannot be reproduced from pinned bytes and reviews")
        selected = choose(by_id, accepted)
        binds = {"preview_manifest_sha256": preview_pin, "preview_selection_sha256": selection_pin,
                 "plan_sha256": plan_pin}
        private = {"schema": OUTPUT_SCHEMA, "rule": RULE, **binds, **flags(), "rows": selected}
        if gate_schema==p.SCHEMA_V2:
            private.update(preview_gate_schema=gate_schema,target_modality="natural_underwater",modality_verified=False)
        data = (h._canonical(private)+"\n").encode("utf-8")
        if len(data) > p.MAX_JSON:
            r.fail("Acquisition priority output exceeds bound")
        r.output_file(fd, output, data)
    selected_roles = Counter(row["role"] for row in selected)
    result = {"schema": RESULT_SCHEMA, "rule": RULE, **binds, **flags(), "output_sha256": h._digest(data),
            "reviewed_previews": len(preview_rows), "accepted_previews": len(accepted), "declared_groups": len(groups),
            "selected_original_candidates": len(selected), "same_group_candidates_not_selected": len(accepted)-len(selected),
            "groups_without_accepted_preview": len(groups)-len(selected),
            "selected_role_counts": {role: selected_roles[role] for role in ROLES}}
    if gate_schema==p.SCHEMA_V2:
        result.update(preview_gate_schema=gate_schema,target_modality="natural_underwater",modality_verified=False)
    return result


class Parser(argparse.ArgumentParser):
    def error(self, message):
        super().error("Invalid development acquisition plan arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("manifest", "manifest-sha256", "selection", "selection-sha256", "plan", "plan-sha256", "output"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.manifest, a.manifest_sha256, a.selection, a.selection_sha256,
                     a.plan, a.plan_sha256, a.output, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError, Warning):
        print("Acquisition plan blocked: invalid private inputs, pins, group declarations, or output.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
