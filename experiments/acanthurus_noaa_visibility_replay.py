"""Retrospective NOAA low-visibility replay; no model or scientific validation."""
from collections import Counter
from contextlib import ExitStack
import importlib.metadata
import json
from pathlib import Path
import platform
import socket
import sys
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import __version__ as PIL_VERSION
from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_gallery_cache as cache
from finder_audit import source_photo_query as q
from finder_audit import source_photo_query_copy_guard as g
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as holds
from finder_audit import source_photo_upload as u
from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, BOX, HOLD, CACHE, MANIFEST, digest, pin, manifest_rows,
    CACHE_MAX_ABS, CACHE_MIN_COSINE)

NOAA = "Finder-Acanthurus-context-noaa-mesophotic-wave1.zip"
SOURCES = {**dict(list(ARCHIVES.items())[:3]), NOAA:
           "d1cd40ab550aeb899c6b2c72141ecc9b4f7d3676c1db5744db18adc168fb506e"}
SELECTION = "630997c94235dd3a544d17efb3457c9efeaaa0793f66052221f66ada93857cc3"
PIXELS = "76453c61c36181c8c71e5e12f765dc1bcd9a4e45ead1c82fec36e98eb4e0d687"
VISIBILITY = "ec3367cbeb0a4592f7867571a67e254fb9e943c61322d474603217efb434d2d5"


def outward_normalize(rect, size):
    x, y, X, Y = rect
    w, height = size
    return [1000*x//w, 1000*y//height, (1000*X+w-1)//w, (1000*Y+height-1)//height]


def actual_intake(raw, box, folder):
    # Counterfactual most favorable declaration: no claim that the fish
    # really is traceable, lateral, or visibly diagnostic.
    with patch.object(u.dual, "run", side_effect=AssertionError("Rejected input reached ranker")), \
            patch.object(u.context, "from_receipt_bytes", side_effect=AssertionError("Rejected input reached context")):
        result = u.run(raw,"unambiguous","lateral","absent",box,root=folder,
            registry="registry16.json",registry_pin=REG,boxes="boxes-rights-hold-registry16.json",
            boxes_pin=BOX,holds_file="rights-hold-registry16.json",holds_pin=HOLD,
            dino_weights="dino.safetensors",dino_config="dino-config.json",
            bio_weights="not_loaded.safetensors",bio_config="not_loaded.json",
            knowledge=Path("docs/fish-keys/knowledge"),ledger=Path("not_loaded.json"),
            ledger_pin="d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4",
            corpus_pin="e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0",
            usage=r.USAGE,query_pin=digest(raw))
    if (result["status"]!="abstain" or result["query"] is not None
            or result["documentary_context"] is not None or result["identified_taxon"] is not None
            or result["reason"]!="manual_focal_box_invalid_or_small"):
        raise ValueError("Low-resolution frame did not abstain before encoding")
    return result["reason"]


def run(folder):
    with ExitStack() as stack:
        zs={}
        for name,sha in SOURCES.items():
            path=folder/name
            if digest(path.read_bytes())!=sha: raise ValueError("Archive changed")
            zs[name]=stack.enter_context(ZipFile(path))
        meta=zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        obj=manifest_rows(meta,"registry16.json",REG); rows=obj["rows"]
        hold=holds.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,rows)
        linked=holds.linked_digital_tokens(rows,hold)
        if len(rows)!=85 or len(linked)!=1: raise ValueError("Bank or hold changed")
        eligible={x["record_id"]:x for x in rows if x["record_id"] not in linked
                  and x["modality"] in s.MODALITIES and x["taxon"]["name"] in s.LABELS
                  and x["taxon"]["rank"]=="species" and obj["audit"][x["record_id"]]["state"] in s.STATES}
        boxes=s.boxes_manifest(pin(meta,"boxes-rights-hold-registry16.json",BOX),REG,eligible)
        holds.require_all_linked_gallery_held(rows,hold,set(boxes))
        gallery=[eligible[k] for k in sorted(boxes)]
        if len(gallery)!=14: raise ValueError("Gallery changed")
        loc={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        if len(loc)!=85: raise ValueError("Restore plan changed")
        cache_raw=pin(meta,"gallery-cache-rights-hold-registry16.json",CACHE)
        runtime=json.loads(cache_raw)["runtime_versions"]
        current={"python":platform.python_version(),"numpy":np.__version__,"pillow":PIL_VERSION,
                 **{x:importlib.metadata.version(x) for x in ("torch","transformers","safetensors")}}
        if any(runtime[k]!=val for k,val in current.items()): raise ValueError("Runtime changed")
        cached=cache.parse_cache(cache_raw,CACHE,REG,BOX,runtime,gallery,boxes)
        # The archive's previous visibility records fix the entire challenge.
        z=zs[NOAA]
        selection=json.loads(pin(z,"noaa-selected-private.json",SELECTION))
        pixels=json.loads(pin(z,"noaa-pixels-manifest-private.json",PIXELS))
        visibility=json.loads(pin(z,"noaa-visibility-private.json",VISIBILITY))
        if not len(selection)==len(pixels)==len(visibility)==5: raise ValueError("Population changed")
        cases=[]; reasons=Counter(); sizes=[]
        for i,(sel,pix,vis) in enumerate(zip(selection,pixels,visibility),1):
            if pix["ordinal"]!=i or vis["ordinal"]!=i or vis["focal_species_character_confirmed"] is not False:
                raise ValueError("Visibility protocol changed")
            raw=pin(z,f"noaa-pixels/source-{i:02d}.png",pix["sha256"])
            crop=pin(z,f"noaa-pixels/source-{i:02d}-crop.png",vis["crop_sha256"])
            if len(raw)!=pix["bytes"]: raise ValueError("Byte count changed")
            im,ci=v._image(raw),v._image(crop)
            if (im.size!=(1920,1200) or ci.size!=(vis["width"],vis["height"])
                    or im.crop(tuple(sel["bbox"])).tobytes()!=ci.tobytes()):
                raise ValueError("Native crop changed")
            if any(digest(x) in {rr["sha256"] for rr in rows} for x in (raw,crop)):
                raise ValueError("Exact bank match")
            # Compare actual upload path on full source annotation and native
            # crop. Never resize the bytes to pass the intake gate.
            reasons["whole:"+actual_intake(raw,outward_normalize(sel["bbox"],im.size),folder)]+=1
            reasons["crop:"+actual_intake(crop,[0,0,1000,1000],folder)]+=1
            sizes.append(list(ci.size)); cases.append((im,ci))
        with patch.object(socket.socket,"connect",d._network_blocked), \
                patch.object(socket.socket,"connect_ex",d._network_blocked), \
                patch.object(socket,"create_connection",d._network_blocked):
            import torch
            d.configure_cpu_threads(torch)
            wb=(folder/"dino.safetensors").read_bytes(); cb=(folder/"dino-config.json").read_bytes()
            if digest(wb)!=h.BACKBONE_SHA256 or digest(cb)!=q.CONFIG_SHA256: raise ValueError("Weights changed")
            model=h.load_backbone_bytes(wb,cb)
            feat=[]; hashes=[]; errors=[]; cosines=[]
            for rr in gallery:
                it=loc[rr["file"]]
                raw=pin(zs[it["archive"]],it["entry"],rr["sha256"])
                if len(raw)!=rr["bytes"] or it["sha256"]!=rr["sha256"] or it["bytes"]!=rr["bytes"]:
                    raise ValueError("Gallery byte mismatch")
                im=v._image(raw); ci=s.crop_image(im,boxes[rr["record_id"]])
                vectors={}
                for key,view in (("whole",im),("crop",ci)):
                    vec=d._dino_descriptor(model,view)
                    old=cached[rr["record_id"]]["dinov2_frozen"][key]
                    errors.append(float(np.max(np.abs(vec-old))));cosines.append(float(np.dot(vec,old)))
                    vectors[key]=vec
                feat.append(vectors);hashes.append(g.fingerprints(im))
            if max(errors)>CACHE_MAX_ABS or min(cosines)<CACHE_MIN_COSINE: raise ValueError("Gallery replay differs")
            ranked={"whole":Counter(),"crop":Counter(),"paired":Counter()};agree=0; candidate=Counter()
            for im,ci in cases:
                # Diagnostic counterfactual only: no scores or labels emitted
                # per frame; native crop is deliberately below product floor.
                iw=d._dino_descriptor(model,im); ic=d._dino_descriptor(model,ci)
                for key,view in (("whole",im),("crop",ci)):
                    candidate[key]+=sum(g.hash_candidate(g.fingerprints(view),x) for x in hashes)
                if any(candidate.values()):raise ValueError("Transformed-hash candidate, withhold counterfactual")
                whole=q.rank_nominal({"whole":iw},gallery,feat,1)[0]["taxon_name"]
                cropped=q.rank_nominal({"whole":ic},gallery,[{"whole":x["crop"]} for x in feat],1)[0]["taxon_name"]
                paired=q.rank_nominal({"whole":iw,"crop":ic},gallery,feat,1)[0]["taxon_name"]
                for key,label in (("whole",whole),("crop",cropped),("paired",paired)):ranked[key][label]+=1
                agree+=len({whole,cropped,paired})==1
            return {"schema":"finder-noaa-low-visibility-replay-dev-v1","usage":r.USAGE,
                    "query_frames":len(cases),"native_crop_sizes":sizes,"gallery_originals":len(gallery),
                    "held_digest_only_or_not_read":len(linked),"held_pixels_decoded":0,
                    "native_gate_reasons":dict(reasons),"ranker_calls_from_product_intake":0,
                    "counterfactual_first_nominal_name_counts":{key:dict(value) for key,value in ranked.items()},
                    "counterfactual_all_three_views_same_top":agree,"hash_pairs_per_view":len(gallery)*len(cases),
                    "transformed_hash_candidates":dict(candidate),"geometry_screen_run":False,
                    "gallery_vector_replay":{"vectors":len(errors),"max_abs":max(errors),"min_cosine":min(cosines)},
                    "encoder_runtime":current,"encoder_revision":h.BACKBONE_REVISION,
                    "source_labels_validated":False,"independence_certified":False,"training_performed":False,
                    "scientific_validation":False,"model_eligible":False,"identified_taxon":None,"confidence":None}


if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("Usage: script private_archive_folder")
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True,allow_nan=False))
