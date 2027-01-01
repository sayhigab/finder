"""Replay two author-captioned panels against bank16; no model evaluation."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image
from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, HOLD, MANIFEST, digest, pin, manifest_rows)
from experiments.acanthurus_mata_documentary_controls import (
    image_features, compare_variant_set, read_pin)
from finder_audit import (naso_field_head as h, naso_field_views as v,
                          source_photo_query_copy_guard as guard,
                          source_photo_rights_hold as rights)

FIGURE = "6704534b7e228803abe64110efdcc5971984274b4451634d461a03793a7ffd8c"
PLAN = "1928d146bb8271e65c0c6ac94ea7c80b7d84efa9ccf3c8bd0c632e1aa76f3e27"
REVIEW = "1eae42de35399ee2bc285e6710c605e0b6f0fc65bdd84269db35be480f402535"


def run(source, bank):
    plan = json.loads(read_pin(source/"plan.json", PLAN))
    review = json.loads(read_pin(source/"review.json", REVIEW))
    if {x["reader"] for x in review["reviewers"]} != {"A","B"}:
        raise ValueError("Two explicit source reviews required")
    cv2 = guard.g._opencv()
    prior_threads = cv2.getNumThreads()
    cv2.setNumThreads(1)
    try:
        detector = cv2.SIFT_create(nfeatures=guard.g.KEYPOINT_LIMIT)
        matcher = cv2.BFMatcher(cv2.NORM_L2)
        with Image.open(io.BytesIO(read_pin(source/"figure1.webp", FIGURE))) as raw:
            if raw.size != tuple(plan["figure_dimensions"]) or raw.format != "WEBP":
                raise ValueError("Unexpected published figure")
            im = raw.convert("RGB")
        variants, info = [], []
        for x in plan["panels"]:
            panel = im.crop(tuple(x["panel_box"]))
            pixels = v._png(panel)
            ims = [panel]
            if x["focal_copy_box"] is not None:
                ims.append(im.crop(tuple(x["focal_copy_box"])))
            variants.append([image_features(a,cv2,detector) for a in ims])
            info.append({"panel":x["label"],"source_label":x["taxon"],
                "panel_dimensions":list(panel.size),"panel_sha256":digest(pixels),
                "focal_copy_dimensions":list(ims[1].size) if len(ims)>1 else None,
                "focal_copy_sha256":digest(v._png(ims[1])) if len(ims)>1 else None,
                "complete_lateral_focal":x["full_lateral_focal"],
                "capture_event_known":False,
                "eligible":False})
        with ExitStack() as stack:
            archives = {}
            for name, sha in list(ARCHIVES.items())[:3]:
                path = bank/name
                if digest(path.read_bytes()) != sha:
                    raise ValueError("Bank archive mismatch")
                archives[name] = stack.enter_context(ZipFile(path))
            meta = archives["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
            rows = manifest_rows(meta,"registry16.json",REG)["rows"]
            held = rights.linked_digital_tokens(rows,rights.read_holds(
                pin(meta,"rights-hold-registry16.json",HOLD),REG,rows))
            loc = {x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
            refs,unsupported = [],0
            for row in rows:
                if row["record_id"] in held or row["rights_state"] != "verified_declared":
                    continue
                item = loc[row["file"]]
                data = pin(archives[item["archive"]],item["entry"],row["sha256"])
                if len(data)!=row["bytes"]:
                    raise ValueError("Original size mismatch")
                try:
                    old = v._image(data)
                except h.NasoFieldError:
                    unsupported += 1
                    continue
                refs.append(image_features(old,cv2,detector))
            if len(rows)!=85 or len(held)!=1 or len(refs)!=82 or unsupported!=2:
                raise ValueError("Expected bank16 custody counts changed")
            for i,vs in zip(info,variants):
                i["exact_bank_matches"] = sum(row["sha256"] in (
                    i["panel_sha256"],i["focal_copy_sha256"]) for row in rows)
                i["bank_copy_screen"] = compare_variant_set(vs,refs,cv2,matcher)
        mutual = compare_variant_set(variants[0],variants[1],cv2,matcher)
        blocked = any(i["exact_bank_matches"] or i["bank_copy_screen"]["hash_candidate_assets"]
            or i["bank_copy_screen"]["geometry_candidate_assets"] for i in info)
        blocked = bool(blocked or mutual["hash_candidate_assets"] or mutual["geometry_candidate_assets"])
        return {"schema":"finder-duran-documentary-replay-v1",
                "figure_sha256":FIGURE,"plan_sha256":PLAN,"review_sha256":REVIEW,
                "bank_registry_rows":len(rows),"bank_decodable_assets":len(refs),
                "held_assets_not_decoded":len(held),"unsupported_assets":unsupported,
                "panels":info,"mutual_copy_screen":mutual,"candidate_copy_review_required":blocked,
                "published_panel_not_camera_original":True,"same_declared_photographer":True,
                "capture_events_certified":0,"gallery_additions":0,
                "independent_groups_certified":0,"scientific_validation":False,
                "accepted_species_identifications":0,"training_performed":False,
                "model_scoring_performed":False}
    finally:
        cv2.setNumThreads(prior_threads)


if __name__ == "__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: script source-private bank-private")
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
