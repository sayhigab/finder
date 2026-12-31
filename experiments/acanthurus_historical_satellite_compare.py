"""Reproduce a bounded retrospective satellite-photo comparison, not a benchmark.

Only previously viewed private originals and the frozen rights-filtered gallery
are used. No gallery promotion, no training, no scientific species estimate.
"""
from collections import defaultdict, Counter
from contextlib import ExitStack
import hashlib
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
from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_components as components
from finder_audit import source_photo_gallery_cache as cache
from finder_audit import source_photo_registry as registry
from finder_audit import source_photo_retrieval as retrieval
from finder_audit import source_photo_rights_hold as holds
from finder_audit import source_photo_query as query

ARCHIVES = {
    "Finder-Acanthurus-bank16-snapshot-1.zip": "e6aa5c08b9403406862c08e4eb6b08e8e71c881a84c6e1896a49f056b612bbb8",
    "Finder-Acanthurus-bank16-snapshot-2.zip": "46e9458bfeb652186d3aedaaede984262afad4ce8d84312c9d131c370ec3fcd2",
    "Finder-Acanthurus-bank16-snapshot-metadata.zip": "258bb999a022bb0860f68565fadf6d66f504e452852476c652df9e65d36c5c60",
    "Finder-Acanthurus-bahianus-pre2024-development.zip": "da23a159127cb463caa996451cd8f8b31cc72636457a2672c301084c768c7e52",
    "Finder-Acanthurus-chirurgus-coeruleus-pre2024-development.zip": "f12b6d39477e6ca12f7d278e46558148bcd84c00aac8d6908a7b9b28e69681f2",
}
REG = "4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6"
BOX = "2705d15eedf2fc406aa9756a7f2e7f854f28eadd2ef69efde0b8410297c3201d"
HOLD = "31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839"
CACHE = "536f172ecf85c5009c89a0546fbb6b669776fe30f749b165d0013c67ca86dabd"
MANIFEST = "e0a8c3d89a8ac160699140cdab93ff440b340ef5c0883ef171799f2ea6ee4c74"
SAT_PINS = ("f0612a98d790f731c0e8c847a6f6fef05cd1f805583874cb366e38a949f9cc7e",
            "56d18d0d2417e2ba9d68beb08593ffc9b938dc77b23d927e3494245fbf433379")
METHODS = ("combined_1nn", "dinov2_1nn", "dinov2_centroid")
# Categories fixed from the previous visibility reviews, before model scores.
# Ordinals are already non-identifying fixture basenames in private archives.
CATEGORIES = {
    "oldB-02": "partial_focal", "oldB-03": "partial_focal",
    "oldB-04": "unresolved_focal", "oldB-05": "unresolved_focal", "oldB-06": "unresolved_focal",
    "oldCD-01": "partial_focal", "oldCD-02": "unresolved_focal", "oldCD-03": "partial_focal",
    "oldCD-04": "broad_lateral_focal", "oldCD-05": "partial_focal",
    "oldCD-06": "broad_lateral_focal", "oldCD-07": "unresolved_focal",
}
CACHE_MAX_ABS = 1e-4
CACHE_MIN_COSINE = 0.99999


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(z, name, expected):
    raw = z.read(name)
    if digest(raw) != expected:
        raise ValueError("Private archive member pin mismatch")
    return raw


def manifest_rows(z, name, sha):
    obj = json.loads(pin(z, name, sha))
    if obj["schema"] != registry.REGISTRY or obj["usage"] != registry.USAGE:
        raise ValueError("Wrong private development registry")
    for row in obj["rows"]:
        registry.check_row(row)
    return obj


def rank_label(vector, rows, feats, method):
    if method not in METHODS or not rows or len(rows) != len(feats):
        raise ValueError("Invalid comparison method or gallery")
    if method == "dinov2_centroid":
        groups = defaultdict(list)
        for row, f in zip(rows, feats):
            groups[row["taxon"]["name"]].append(f["dinov2"])
        scores = {}
        for name, vs in groups.items():
            centroid = np.mean(vs, axis=0, dtype=np.float64)
            norm = np.linalg.norm(centroid)
            if not np.isfinite(norm) or norm <= 0:
                raise ValueError("Degenerate centroid")
            scores[name] = float(np.dot(vector["dinov2"], centroid/norm))
        if not all(np.isfinite(list(scores.values()))):
            raise ValueError("Non-finite centroid score")
        return min(scores, key=lambda name: (-scores[name], name))
    k = "dinov2" if method == "dinov2_1nn" else "combined"
    scores = [float(np.dot(vector[k], f[k])) for f in feats]
    if not all(np.isfinite(scores)):
        raise ValueError("Non-finite score")
    j = min(range(len(rows)), key=lambda i:(-scores[i], rows[i]["sha256"]))
    return rows[j]["taxon"]["name"]


def run(folder, weights, config, policy="provenance"):
    if policy not in ("provenance", components.CURRENT_POLICY):
        raise ValueError("Unknown replay provenance policy")
    started = time.monotonic()
    # Read/archive only authorized pinned existing development assets.
    with ExitStack() as stack:
        zs = {}
        for name, sha in ARCHIVES.items():
            p = folder/name
            if digest(p.read_bytes()) != sha:
                raise ValueError("Archive pin mismatch")
            zs[name] = stack.enter_context(ZipFile(p))
        meta = zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        r = manifest_rows(meta, "registry16.json", REG)
        registry_rows = r["rows"]
        satnames = list(ARCHIVES)[-2:]
        satellites = [(zs[n], manifest_rows(zs[n],"registry1.json",sp)) for n,sp in zip(satnames,SAT_PINS)]
        satrows = [q for _,obj in satellites for q in obj["rows"]]
        if len(registry_rows)!=85 or {row["record_id"] for row in satrows} != set(CATEGORIES) or len(satrows)!=12:
            raise ValueError("Frozen population changed")
        hold = holds.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,registry_rows)
        if len(hold)!=1:
            raise ValueError("Rights hold changed")
        eligible = {row["record_id"]:row for row in registry_rows if row["record_id"] not in hold and row["modality"] in retrieval.MODALITIES and row["taxon"]["name"] in retrieval.LABELS and r["audit"][row["record_id"]]["state"] in retrieval.STATES}
        boxes = retrieval.boxes_manifest(pin(meta,"boxes-rights-hold-registry16.json",BOX),REG,eligible)
        gallery = [eligible[k] for k in sorted(boxes)]
        if len(gallery)!=14:
            raise ValueError("Frozen gallery changed")
        holds.require_all_linked_gallery_held(registry_rows,hold,set(boxes))
        manifest = json.loads(pin(meta,"restore-snapshot.json",MANIFEST))
        locators = {x["file"]:x for x in manifest["originals"]}
        if len(locators)!=85:
            raise ValueError("Gallery restore manifest mismatch")
        raw_cache = pin(meta,"gallery-cache-rights-hold-registry16.json",CACHE)
        cache_obj = json.loads(raw_cache); runtime = cache_obj["runtime_versions"]
        current = {"python":platform.python_version(),"numpy":np.__version__,"pillow":PIL_VERSION,**{x:importlib.metadata.version(x) for x in ("torch","transformers","safetensors")}}
        if any(runtime[k]!=val for k,val in current.items()):
            raise ValueError("Pinned DINO runtime mismatch")
        cached = cache.parse_cache(raw_cache,CACHE,REG,BOX,runtime,gallery,boxes)
        # Do not load held pixels; only selected gallery and satellite bytes.
        groups = components.components(registry_rows+satrows, policy)
        incomplete = {groups[x["record_id"]] for x in registry_rows+satrows if x["source_event"] is None or x["photo_credit"] is None}
        with patch.object(socket.socket,"connect",d._network_blocked), patch.object(socket.socket,"connect_ex",d._network_blocked),patch.object(socket,"create_connection",d._network_blocked):
            import torch
            d.configure_cpu_threads(torch)
            # Verify pinned source bytes and built-in architecture before load.
            model = h.load_backbone_bytes(weights.read_bytes(),config.read_bytes())
            features=[]; deviations=[]; cosines=[]
            for row in gallery:
                item = locators[row["file"]]
                if item["sha256"]!=row["sha256"] or item["bytes"]!=row["bytes"]:
                    raise ValueError("Gallery locator identity mismatch")
                raw=pin(zs[item["archive"]],item["entry"],row["sha256"])
                im=v._image(raw)
                vec=d._dino_descriptor(model,im)
                old=cached[row["record_id"]]["dinov2_frozen"]["whole"]
                deviations.append(float(np.max(np.abs(vec-old)))); cosines.append(float(np.dot(vec,old)))
                features.append({"combined":d.descriptors(im)["combined"],"dinov2":vec})
            if max(deviations)>CACHE_MAX_ABS or min(cosines)<CACHE_MIN_COSINE:
                raise ValueError("DINO reference replay outside frozen numerical tolerance")
            categories = {x:{"queries":0,"supported_nominal_queries":0,"unsupported_queries":0,"withheld_no_focal":0,"candidate_lists_generated":0,"nominal_hits":dict.fromkeys(METHODS,0),"methods_agree_top":0} for x in set(CATEGORIES.values())}
            labels = Counter();gallery_counts=[]
            for z,obj in satellites:
                for row in obj["rows"]:
                    category=CATEGORIES[row["record_id"]];out=categories[category];out["queries"]+=1
                    label=row["taxon"]["name"]
                    if row["rights_state"]!="verified_declared" or obj["audit"][row["record_id"]]["state"] not in retrieval.STATES:
                        raise ValueError("Satellite rights or state changed")
                    if category=="unresolved_focal":
                        out["withheld_no_focal"]+=1
                        continue
                    allowed=[j for j,x in enumerate(gallery) if groups[row["record_id"]] not in incomplete and groups[x["record_id"]]!=groups[row["record_id"]] and retrieval.allowed(row,x)]
                    roster=[gallery[j] for j in allowed]; feat=[features[j] for j in allowed]
                    # No nominal comparison if a label or contrast is missing.
                    available={x["taxon"]["name"] for x in roster}
                    if label not in available or len(available & retrieval.TARGETS)<query.MIN_TARGET_LABELS or retrieval.CONTROL not in available:
                        out["unsupported_queries"]+=1;continue
                    raw=pin(z,row["file"],row["sha256"]);im=v._image(raw)
                    if len(raw)!=row["bytes"]:
                        raise ValueError("Satellite size mismatch")
                    vec={"combined":d.descriptors(im)["combined"],"dinov2":d._dino_descriptor(model,im)}
                    got={m:rank_label(vec,roster,feat,m) for m in METHODS}
                    out["supported_nominal_queries"]+=1;out["candidate_lists_generated"]+=1
                    out["methods_agree_top"]+=len(set(got.values()))==1
                    for m in METHODS:out["nominal_hits"][m]+=got[m]==label
                    labels[label]+=1; gallery_counts.append(len(roster))
                    # Private in-memory only; not emit record IDs or scores.
        return {"schema":"finder-historical-satellite-dino-replay-dev-v1","usage":registry.USAGE,
                "encoder":{"name":h.BACKBONE,"revision":h.BACKBONE_REVISION,"weights_sha256":h.BACKBONE_SHA256,"config_sha256":query.CONFIG_SHA256,"runtime":current},
                "bank16_registry":REG,"gallery_boxes":BOX,"gallery_cache":CACHE,"gallery_originals":len(gallery),"rights_hold_not_decoded":len(hold),"historical_satellite_queries":len(satrows),
                "numerical_replay":{"predeclared_max_abs":CACHE_MAX_ABS,"predeclared_min_cosine":CACHE_MIN_COSINE,"actual_max_abs":max(deviations),"actual_min_cosine":min(cosines),"whole_reference_vectors":len(features)},
                "review_strata":categories,"eligible_nominal_queries_by_source_label":dict(labels),"min_filtered_gallery":min(gallery_counts,default=0),"max_filtered_gallery":max(gallery_counts,default=0),
                "candidate_comparison_rule":"whole_only_leave_declared_provenance_component_out_v1" if policy == "provenance" else "whole_only_leave_declared_provenance_component_out_v2","gallery_promotion":False,"training_performed":False,"scientific_validation":False,"independence_certified":False,"model_eligible":False,"identified_taxon":None,"confidence":None,"status":"abstain","elapsed_seconds":round(time.monotonic()-started,3)}


if __name__=="__main__":
    if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != "--explicit-provenance"):
        raise SystemExit("Usage: script private_archive_folder pinned_weights pinned_config [--explicit-provenance]")
    policy = components.CURRENT_POLICY if len(sys.argv) == 5 else "provenance"
    print(json.dumps(run(*map(Path,sys.argv[1:4]), policy=policy),sort_keys=True,indent=2,allow_nan=False))
