"""Replay declared grouping policies on pinned historical metadata, not pixels."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import acanthurus_historical_satellite_compare as wave
from finder_audit import source_photo_components as c
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights
from finder_audit import source_photo_query as q


def run(folder):
    with ExitStack() as stack:
        names = list(wave.ARCHIVES)[2:]
        z = {}
        for name in names:
            p = folder / name
            if wave.digest(p.read_bytes()) != wave.ARCHIVES[name]:
                raise ValueError("Registry archive pin mismatch")
            z[name] = stack.enter_context(ZipFile(p))
        meta = z[names[0]]
        bank = wave.manifest_rows(meta, "registry16.json", wave.REG)
        sats = [row for name, pin in zip(names[1:], wave.SAT_PINS)
                for row in wave.manifest_rows(z[name], "registry1.json", pin)["rows"]]
        rows = bank["rows"] + sats
        if len(bank["rows"]) != 85 or len(sats) != 12 or {x["record_id"] for x in sats} != set(wave.CATEGORIES):
            raise ValueError("Historical cohort changed")
        hold = rights.read_holds(wave.pin(meta, "rights-hold-registry16.json", wave.HOLD), wave.REG, bank["rows"])
        eligible = {x["record_id"]: x for x in bank["rows"] if x["record_id"] not in hold
                    and x["modality"] in s.MODALITIES and x["taxon"]["name"] in s.LABELS
                    and bank["audit"][x["record_id"]]["state"] in s.STATES}
        boxes = s.boxes_manifest(wave.pin(meta, "boxes-rights-hold-registry16.json", wave.BOX), wave.REG, eligible)
        gallery = [eligible[k] for k in sorted(boxes)]
        if len(hold) != 1 or len(gallery) != 14:
            raise ValueError("Rights-filtered gallery changed")
        rights.require_all_linked_gallery_held(bank["rows"], hold, set(boxes))
        old = c.components(rows, "provenance")
        new = c.components(rows, c.CURRENT_POLICY)
        # The v2 policy only adds declared grouping edges, never removes them.
        transitions = {}
        for key in old:
            if transitions.setdefault(old[key], new[key]) != new[key]:
                raise ValueError("Unexpected component split")
        counts = {}
        for cat in sorted(set(wave.CATEGORIES.values())):
            per = Counter()
            for row in sats:
                if wave.CATEGORIES[row["record_id"]] != cat:
                    continue
                matched = []
                for mapping in (old, new):
                    group = mapping[row["record_id"]]
                    incomplete = any(mapping[x["record_id"]] == group and
                                     (x["source_event"] is None or x["photo_credit"] is None) for x in rows)
                    matched.append({x["record_id"] for x in gallery
                                    if not incomplete and mapping[x["record_id"]] != group and s.allowed(row, x)})
                if not matched[1] <= matched[0]:
                    raise ValueError("New rule admitted excluded reference")
                actual, _ = q.filter_gallery(rows, gallery, row["sha256"])
                if {x["record_id"] for x in actual} != matched[1]:
                    raise ValueError("Production query differs from exclusion replay")
                per["queries"] += 1
                per["queries_with_more_exclusions"] += matched[1] != matched[0]
                per["additional_query_reference_exclusions"] += len(matched[0] - matched[1])
            counts[cat] = dict(per)
        return {"schema": "finder-explicit-provenance-replay-v1", "usage": r.USAGE,
                "registry_rows": len(rows), "gallery_rows": len(gallery), "rights_hold_rows": len(hold),
                "old_proxy_components": len(set(old.values())), "new_proxy_components": len(set(new.values())),
                "gallery_old_proxy_components": len({old[x["record_id"]] for x in gallery}),
                "gallery_new_proxy_components": len({new[x["record_id"]] for x in gallery}),
                "historic_satellite_strata": counts, "no_pixels_decoded": True,
                "identity_certified": False, "independence_certified": False,
                "scientific_validation": False, "training_performed": False, "model_eligible": False}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: script private_archive_folder")
    print(json.dumps(run(Path(sys.argv[1])), indent=2, sort_keys=True, allow_nan=False))
