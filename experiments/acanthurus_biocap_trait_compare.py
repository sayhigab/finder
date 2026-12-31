"""Recompare exact pre-existing, blindly reviewed colour crops with BioCAP.

The original BioCLIP rankings and two readings were frozen earlier.
Only the intersection with the current rights-filtered gallery is used;
no new private labels, prompts, scores, or taxonomy are published.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch
import zipfile

import acanthurus_biocap_compare as cap
from finder_audit import source_photo_bioclip_trait as trait
from finder_audit import source_photo_parts as p

r, v, h, s, hold, d, b = cap.r, cap.v, cap.h, cap.s, cap.hold, cap.d, cap.b
OLD_ARCHIVE = "917df7a96199e170341056598b010c056b3060d147500e980bf0ab0b14750c43"
TRAIT_ARCHIVE = "581be038cc60fe0d5e8c8c14d79075a058ba4df72ead20b630563b4efe163535"
TRAIT_PLAN = "d176c797b6a9ed3f93a7da17cc5dbacdcb083a74440b62bf7ff17b559f60c142"
OLD_RESULT = "9eed19b3de5ad306db9d45f093d7756f2f28affe5c3039ae659582bc394012a5"
STATES = {"yellow_or_orange_edge": "yellow_orange",
          "white_or_light_blue_edge": "white_light_blue",
          "orange_or_red_margin": "orange_red",
          "light_blue_or_white_margin": "light_blue_white"}
ALLOWED = {"caudal_posterior": {"yellow_or_orange_edge", "white_or_light_blue_edge"},
           "dorsal_margin": {"orange_or_red_margin", "light_blue_or_white_margin"}}


def read_json_member(archive, name, pin, *, array=False):
    info = archive.getinfo(name)
    if info.file_size > 2*1024*1024:
        r.fail("Oversized archival JSON")
    raw = archive.read(info)
    v._pin(raw, pin, "archival JSON")
    if not array:
        return h._json(raw, "archival JSON")
    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=h._unique_object, parse_constant=h._reject_constant)
    if not isinstance(obj, list) or len(obj) > 64:
        r.fail("Invalid archival JSON list")
    return obj


def tally(part, readings, old, new):
    a, b0 = readings
    if a not in ALLOWED[part] | {"other", "unknown"} or b0 not in ALLOWED[part] | {"other", "unknown"}:
        r.fail("Unrecognized reader state")
    c = Counter(regions=1, old_ranked=int(old is not None), biocap_ranked=int(new is not None))
    if a != b0:
        c["discordance"] += 1
    elif a in ("other", "unknown"):
        c["agreed_" + a] += 1
    else:
        c["applicable_agreement"] += 1
        c["old_nominal_matches"] += old == STATES[a]
        c["biocap_nominal_matches"] += new == STATES[a]
    return c


def compare(a):
    from io import BytesIO
    with v._root_fd(a.archive_root) as afd, v._root_fd(a.private_root) as fd, v._root_fd(a.model_root) as mfd:
        old_data = v._private_read(afd, a.old_archive, 16*1024*1024, "prior source archive")
        trait_data = v._private_read(afd, a.trait_archive, 2*1024*1024, "prior trait readings")
        v._pin(old_data, OLD_ARCHIVE, "prior source archive")
        v._pin(trait_data, TRAIT_ARCHIVE, "prior trait readings")
        with zipfile.ZipFile(BytesIO(old_data)) as old_zip, zipfile.ZipFile(BytesIO(trait_data)) as tr_zip:
            plan = read_json_member(tr_zip, "trait-comparison-plan.json", TRAIT_PLAN)
            if plan["prompts_sha256"] != trait.prompts_pin():
                r.fail("Prompt set changed")
            mapping = read_json_member(tr_zip, "trait-blind-mapping.json", plan["mapping_sha256"])
            old_result = read_json_member(tr_zip, "trait-real-private.json", OLD_RESULT, array=True)
            readings = [read_json_member(tr_zip, "finder-trait-reader-"+reader+".json",
                                         plan["reader_"+reader+"_sha256"], array=True) for reader in ("a", "b")]
            old_boxes = read_json_member(old_zip, "lote12/boxes-lote12-frozen.json", plan["boxes_sha256"])
            old_regions = read_json_member(old_zip, "lote12/regions-lote12-frozen.json", plan["regions_sha256"])
        ancillary = [a.registry, a.boxes, a.holds, a.regions]
        obj, gallery, boxes, _ = s.reviewed_gallery(fd, a.registry, a.registry_sha256,
                                                     a.boxes, a.boxes_sha256, ancillary)
        raw = v._private_read(fd, a.holds, hold.MAX_JSON, "rights hold")
        v._pin(raw, a.holds_sha256, "rights hold")
        held = hold.read_holds(raw, a.registry_sha256, obj["rows"])
        if set(held) & set(boxes):
            r.fail("Held asset still present")
        hold.require_all_linked_gallery_held(obj["rows"], held, set(boxes))
        _, rows, boxes1, regions, _ = p.reviewed_regions(fd, a.registry, a.registry_sha256,
                                                        a.boxes, a.boxes_sha256,
                                                        a.regions, a.regions_sha256, ancillary)
        if boxes1 != boxes:
            r.fail("Focal box disagreement")
        current = {row["record_id"]: row for row in rows}
        prior_boxes = {row["record_id"]: row for row in old_boxes["rows"]}
        prior_regions = {row["record_id"]: row for row in old_regions["rows"]}
        if set(mapping) != set(plan["tokens"]) or len(plan["tokens"]) != len(mapping):
            r.fail("Prior cohort mismatch")
        if not set(current) <= {x["record_id"] for x in mapping.values()}:
            r.fail("Unreviewed new region in comparison")
        results = {x["token"]: x for x in old_result}
        read = [{(x["token"], x["region"]): x["state"] for x in y} for y in readings]
        work = []
        for token in plan["tokens"]:
            x = mapping[token]
            record = x["record_id"]
            if record in held:
                continue
            if record not in current:
                r.fail("Prior non-held approved region disappeared")
            row = current[record]
            if (row["sha256"] != x["original_sha256"] or
                prior_boxes[record]["original_sha256"] != row["sha256"] or
                prior_regions[record]["original_sha256"] != row["sha256"] or
                s.union_boxes(prior_boxes[record]["readings"]) != boxes[record]):
                r.fail("Original or focal crop binding differs")
            for part in p.REGIONS:
                if list(regions[record][part]) != list(x["regions"][part]) or p.region_box(
                        prior_regions[record]["regions"][part]) != regions[record][part]:
                    r.fail("Region crop binding differs")
            focal = p.read_focal(fd, row, boxes[record])
            previous = results[token]
            if previous["result"]["prompts_sha256"] != trait.prompts_pin():
                r.fail("Prior ranking prompt binding differs")
            for i, (attribute, part, first, second) in enumerate(trait.CONTRASTS):
                im = p.crop_region(focal, regions[record][part])
                baseline = previous["result"]["character_rankings"][i]
                rank = baseline["ranking"]
                if (im is None or baseline["character_id"] != attribute or baseline["state"] != "unknown"
                    or (rank and set(rank) != {first[0], second[0]})):
                    r.fail("Prior ranking or crop invalid")
                pair_read = tuple(x[(token, part)] for x in read)
                work.append((i, attribute, part, first, second, im, pair_read, rank[0] if rank else None))

        metrics = {part: Counter() for part in p.REGIONS}
        with patch.object(socket.socket, "connect", d._network_blocked), \
             patch.object(socket.socket, "connect_ex", d._network_blocked), \
             patch.object(socket, "create_connection", d._network_blocked):
            torch, model, transform = cap.load_biocap(mfd)
            import open_clip
            text = trait.text_features(torch, open_clip, model)
            for i, attribute, part, first, second, im, pair_read, old in work:
                image = b.descriptor(torch, model, transform, im)
                result = trait.alternatives(attribute, (first[0], second[0]), image, text[2*i:2*i+2])
                if result["confirmed_state"] is not None or result["state"] != "unknown":
                    r.fail("Character must remain unknown")
                ranking = result["ranking"]
                metrics[part].update(tally(part, pair_read, old, ranking[0] if ranking else None))
    return {"schema": "finder-acanthurus-biocap-trait-dev-v1", "usage": r.USAGE,
            "previously_viewed": True, "prompts_sha256": trait.prompts_pin(),
            "biocap_revision": cap.REVISION, "biocap_weights_sha256": cap.WEIGHTS,
            "original_trait_plan_sha256": TRAIT_PLAN, "regions_sha256": a.regions_sha256,
            "regions": len(work), "paired_originals": len(work)//2,
            "prior_originals_excluded_by_rights": len(mapping)-len(current),
            "metrics": {part: dict(metric) for part, metric in metrics.items()},
            "state": "unknown", "identification": None, "confidence": None,
            "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "model_eligible": False, "status": "abstain"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private-root", "model-root", "archive-root"):
        parser.add_argument("--"+name, type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256",
                 "holds", "holds-sha256", "regions", "regions-sha256",
                 "old-archive", "trait-archive"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        print(json.dumps(compare(a), sort_keys=True, indent=2, allow_nan=False))
    except (h.NasoFieldError, ValueError, OSError, TypeError, RuntimeError,
            KeyError, ImportError, Warning, zipfile.BadZipFile):
        print("Trait comparator blocked: invalid prior evidence, geometry, or model.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
