"""Fixed outside-focal-box control on prior development photos, not fish absence."""
from collections import Counter
from contextlib import ExitStack
import importlib.metadata
import json
from pathlib import Path
import platform
import socket
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import __version__ as PIL_VERSION
if __package__:
    from . import acanthurus_historical_satellite_compare as wave
else:
    import acanthurus_historical_satellite_compare as wave
from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_gallery_cache as cache
from finder_audit import source_photo_registry as registry
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

MARGIN = 50  # 5% of each image dimension beyond the reviewed focal box.
MIN_AREA = 100_000  # 10% of the complete image.
VIEWS = (("whole", "whole"), ("crop", "crop"), ("outside", "outside"),
         ("outside", "whole"))
# Anonymous contact sheet of the 13 geometry-eligible strips, in frozen
# gallery sort order, reviewed before extracting vectors. One AI-assisted
# reading only, not authenticated labels or proof of fish absence.
VISIBLE_FISH = frozenset((1, 2, 4, 9))
AMBIGUOUS = frozenset((7, 10))


def outside_box(size, box):
    """Largest of four non-overlapping-with-focal strips, fixed tie order."""
    if (len(size) != 2 or any(type(x) is not int or x <= 0 for x in size)
            or len(box) != 4 or any(type(x) is not int for x in box)
            or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)):
        raise ValueError("Invalid outside focal geometry")
    w, ht = size
    x0, y0, x1, y1 = box
    # Integer floor/ceil away from the focal box, including margin.
    left = max(0, x0-MARGIN)*w//1000
    top = max(0, y0-MARGIN)*ht//1000
    right = (min(1000,x1+MARGIN)*w+999)//1000
    bottom = (min(1000,y1+MARGIN)*ht+999)//1000
    options = ((0,0,w,top), (0,bottom,w,ht), (0,0,left,ht), (right,0,w,ht))
    def area(b):
        return (b[2]-b[0])*(b[3]-b[1])
    good = [b for b in options if b[2]-b[0] >= 160 and b[3]-b[1] >= 90
            and area(b)*1_000_000 >= MIN_AREA*w*ht]
    return max(good, key=area, default=None)


def nominal(rows, features, all_rows):
    if len(rows) != len(features):
        raise ValueError("Feature count mismatch")
    supported, no_match, no_contrast = s.comparison_support(rows, all_rows)
    out, whole_labels = {}, {}
    for query_view, gallery_view in VIEWS:
        hits, agreement = 0, 0
        for i, refs in supported:
            scores = {j:float(np.dot(features[i][query_view], features[j][gallery_view])) for j in refs}
            if not all(np.isfinite(list(scores.values()))):
                raise ValueError("Non-finite nominal score")
            j = min(refs, key=lambda j:(-scores[j],rows[j]["sha256"]))
            got = rows[j]["taxon"]["name"]
            hits += got == rows[i]["taxon"]["name"]
            if query_view == gallery_view == "whole":
                whole_labels[i] = got
            agreement += got == whole_labels[i]
        out[query_view+"_to_"+gallery_view] = {"nominal_hits":hits,
                "agreement_with_whole_to_whole":agreement,"supported_queries":len(supported)}
    return {"supported_queries":len(supported),
            "queries_without_nominal_match":no_match,"queries_without_contrast":no_contrast,
            "paired_comparisons":out}


def run(folder, weights, config):
    started = time.monotonic()
    with ExitStack() as stack:
        zs = {}
        for name, sha in list(wave.ARCHIVES.items())[:3]:
            p = folder/name
            if wave.digest(p.read_bytes()) != sha:
                raise ValueError("Archive pin mismatch")
            zs[name] = stack.enter_context(ZipFile(p))
        meta = zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        bank = wave.manifest_rows(meta, "registry16.json", wave.REG)
        rows = bank["rows"]
        hold = rights.read_holds(wave.pin(meta,"rights-hold-registry16.json",wave.HOLD),wave.REG,rows)
        eligible = {r["record_id"]:r for r in rows if r["record_id"] not in hold
                    and r["modality"] in s.MODALITIES and r["taxon"]["name"] in s.LABELS
                    and bank["audit"][r["record_id"]]["state"] in s.STATES}
        boxes = s.boxes_manifest(wave.pin(meta,"boxes-rights-hold-registry16.json",wave.BOX),wave.REG,eligible)
        gallery = [eligible[k] for k in sorted(boxes)]
        if len(rows)!=85 or len(hold)!=1 or len(gallery)!=14:
            raise ValueError("Frozen rights-filtered gallery changed")
        rights.require_all_linked_gallery_held(rows,hold,set(boxes))
        manifest = json.loads(wave.pin(meta,"restore-snapshot.json",wave.MANIFEST))
        locators = {x["file"]:x for x in manifest["originals"]}
        if len(locators)!=85:
            raise ValueError("Gallery locator manifest changed")
        raw_cache = wave.pin(meta,"gallery-cache-rights-hold-registry16.json",wave.CACHE)
        runtime = json.loads(raw_cache)["runtime_versions"]
        current = {"python":platform.python_version(),"numpy":np.__version__,"pillow":PIL_VERSION,
                   **{x:importlib.metadata.version(x) for x in ("torch","transformers","safetensors")}}
        if any(runtime[k]!=val for k,val in current.items()):
            raise ValueError("Pinned runtime mismatch")
        cached = cache.parse_cache(raw_cache,wave.CACHE,wave.REG,wave.BOX,runtime,gallery,boxes)
        chosen, crops, visibility = [], [], Counter()
        # Select geometrically before any embedding or ranking. No rights-held
        # image is decoded, no outside strip is labeled as nonfish.
        for row in gallery:
            item = locators[row["file"]]
            if item["sha256"]!=row["sha256"] or item["bytes"]!=row["bytes"]:
                raise ValueError("Gallery locator mismatch")
            raw = wave.pin(zs[item["archive"]],item["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:
                raise ValueError("Gallery original size mismatch")
            im = v._image(raw)
            box = outside_box(im.size,boxes[row["record_id"]])
            visibility["eligible" if box is not None else "no_valid_outside_strip"]+=1
            if box is not None:
                chosen.append(row);crops.append(im.crop(box))
        if len(chosen) != 13:
            raise ValueError("Pre-viewed geometry cohort changed")
        no_obvious = [i for i in range(len(chosen))
                      if i+1 not in VISIBLE_FISH | AMBIGUOUS]
        features = []
        with patch.object(socket.socket,"connect",d._network_blocked),patch.object(socket.socket,"connect_ex",d._network_blocked),patch.object(socket,"create_connection",d._network_blocked):
            import torch
            d.configure_cpu_threads(torch)
            model = h.load_backbone_bytes(weights.read_bytes(),config.read_bytes())
            for row,crop in zip(chosen,crops):
                old = cached[row["record_id"]]["dinov2_frozen"]
                features.append({"whole":old["whole"],"crop":old["crop"],
                                 "outside":d._dino_descriptor(model,crop)})
        result = nominal(chosen,features,rows)
        secondary = nominal([chosen[i] for i in no_obvious],
                            [features[i] for i in no_obvious], rows)
        return {"schema":"finder-outside-focal-dev-v1","usage":registry.USAGE,
                "registry_rows":len(rows),"gallery_rows":len(gallery),"rights_hold_not_decoded":len(hold),
                "outside_rule":{"margin_normalized":MARGIN,"min_area_normalized":MIN_AREA,
                   "min_pixels":[160,90],"tie_order":["top","bottom","left","right"]},
                "outside_geometry_counts":dict(visibility),
                "paired_gallery_nominal_labels":dict(Counter(x["taxon"]["name"] for x in chosen)),
                "comparison_rule":s.COMPARISON_RULE,"encoder":{"name":h.BACKBONE,"revision":h.BACKBONE_REVISION,
                "weights_sha256":h.BACKBONE_SHA256,"config_sha256":wave.query.CONFIG_SHA256,"runtime":current},
                "gallery_cache_sha256":wave.CACHE,"outside_fish_absence_verified":False,
                "preview_review":{"method":"single_ai_assisted_anonymous_contact_sheet_before_scores",
                   "visible_fish_or_parts":len(VISIBLE_FISH),"ambiguous":len(AMBIGUOUS),
                   "no_obvious_fish_in_preview":len(no_obvious),"independent_review":False},
                "secondary_no_obvious_fish_preview":secondary,
                "training_performed":False,"scientific_validation":False,"independence_certified":False,
                "model_eligible":False,"status":"abstain","confidence":None,"identified_taxon":None,
                **result,"elapsed_seconds":round(time.monotonic()-started,3)}


if __name__ == "__main__":
    if len(sys.argv)!=4:
        raise SystemExit("Usage: script private_archive_folder pinned_weights pinned_config")
    print(json.dumps(run(*map(Path,sys.argv[1:])), sort_keys=True,indent=2,allow_nan=False))
