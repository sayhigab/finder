"""Photometric stress of fixed Acanthurus reference retrieval, development only."""
import argparse
import json
from pathlib import Path
import socket
import statistics
import sys
import time
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageOps

from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_components as c
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

RULE = "fixed_red_attenuation_dim_and_grayscale_query_only_v1"
CONDITIONS = ("original", "dim_all_65pct", "red55_green85_blue100", "grayscale")
METHODS = ("dinov2_rgb", "dinov2_gray", "hog_shape", "rgb_histogram")


def transform(im, condition):
    if im.mode != "RGB":
        r.fail("Opaque RGB required")
    if condition == "original":
        return im
    if condition == "grayscale":
        return ImageOps.grayscale(im).convert("RGB")
    gains = {"dim_all_65pct": (65,65,65), "red55_green85_blue100": (55,85,100)}.get(condition)
    if gains is None:
        r.fail("Unknown fixed color stress")
    return im.point([min(255,(value*gain+50)//100) for gain in gains for value in range(256)])


def describe(model, im):
    simple = d.descriptors(im)
    gray = transform(im, "grayscale")
    rgb = d._dino_descriptor(model,im)
    # No duplicate inference on a grayscale input.
    gray_vector = d._dino_descriptor(model,gray) if im.tobytes()!=gray.tobytes() else rgb
    return {"dinov2_rgb":rgb,"dinov2_gray":gray_vector,
            "hog_shape":simple["shape"],"rgb_histogram":simple["color"]}


def score(rows, supported, reference, queries):
    result = {}
    for view in ("whole","crop"):
        result[view] = {}
        for method in METHODS:
            original = {}
            for condition in CONDITIONS:
                hits = stable = 0
                similarity = []
                for i, gallery in supported:
                    feat = queries[condition][i][view][method]
                    ref = reference[i][view][method]
                    def cosine(j):
                        value = float(np.dot(feat, reference[j][view][method]))
                        if not np.isfinite(value):
                            r.fail("Invalid feature similarity")
                        return value
                    j = min(gallery,key=lambda k:(-cosine(k),rows[k]["sha256"]))
                    nominal = rows[j]["taxon"]["name"]
                    hits += nominal == rows[i]["taxon"]["name"]
                    if condition=="original":
                        original[i] = nominal
                    stable += nominal == original[i]
                    similarity.append(float(np.dot(feat,ref)))
                if not all(np.isfinite(x) for x in similarity):
                    r.fail("Invalid paired similarity")
                result[view].setdefault(method,{})[condition] = {
                    "queries":len(supported),"nominal_matches":hits,
                    "top_nominal_same_as_original":stable,
                    "mean_same_image_feature_similarity":statistics.mean(similarity),
                    "minimum_same_image_feature_similarity":min(similarity)}
    return result


def gallery(fd, registry, registry_pin, boxes_file, boxes_pin, holds_file, holds_pin, ancillary):
    obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
    all_rows, audit = obj["rows"],obj["audit"]
    if not isinstance(audit,dict) or set(audit)!={x["record_id"] for x in all_rows}:
        r.fail("Invalid pinned audit coverage")
    raw = v._private_read(fd,holds_file,rights.MAX_JSON,"rights hold")
    v._pin(raw,holds_pin,"rights hold")
    held = rights.read_holds(raw,registry_pin,all_rows)
    mapping = c.components(all_rows,"digital")
    hold_groups = {mapping[token] for token in held}
    excluded = {token for token,group in mapping.items() if group in hold_groups}
    eligible = {}
    for row in all_rows:
        token = row["record_id"]
        if token in excluded:
            continue
        a = audit[token]
        if (a["state"] not in s.STATES or a["representative"]!=token
                or row["modality"] not in s.MODALITIES or row["taxon"]["rank"]!="species"
                or row["taxon"]["name"] not in s.LABELS):
            continue
        if (row["rights_state"]!="verified_declared" or row["photo_credit"] is None
                or row["license"] not in r.LICENSES or r.LICENSES[row["license"]]!=row["license_url"]
                or row["rights_evidence_url"] is None):
            r.fail("Eligible original lacks declared rights")
        eligible[token]=row
    if set(ancillary)&{row["file"] for row in all_rows}:
        r.fail("Ancillary files cannot be originals")
    raw = v._private_read(fd,boxes_file,r.MAX_JSON,"box manifest")
    v._pin(raw,boxes_pin,"box manifest")
    boxes = s.boxes_manifest(raw,registry_pin,eligible)
    rights.require_all_linked_gallery_held(all_rows,held,set(boxes))
    rows=[eligible[k] for k in sorted(boxes)]
    support, no_match, no_contrast = s.comparison_support(rows,all_rows)
    if not support:
        r.fail("No supported retrospective queries")
    return rows, boxes, support, len(excluded), no_match, no_contrast


def run(root, registry, registry_pin, boxes_file, boxes_pin, holds_file, holds_pin, weights, config, usage):
    ancillary = [registry,boxes_file,holds_file,weights,config]
    if usage!=r.USAGE or len(set(ancillary))!=len(ancillary):
        r.fail("Distinct pinned development inputs required")
    reference, queries = {}, {k:{} for k in CONDITIONS}
    elapsed=[]
    with v._root_fd(root) as fd:
        rows,boxes,supported,excluded,no_match,no_contrast = gallery(fd,registry,registry_pin,boxes_file,boxes_pin,holds_file,holds_pin,ancillary)
        supported_ids = {i for i,_ in supported}
        with patch.object(socket.socket,"connect",d._network_blocked),patch.object(socket,"create_connection",d._network_blocked):
            model = d._load_dino(fd,weights,config)
            import torch, transformers
            versions={"torch":torch.__version__,"transformers":transformers.__version__,"threads":torch.get_num_threads()}
            for i,row in enumerate(rows):
                raw = v._private_read(fd,row["file"],h.MAX_IMAGE_BYTES,"reviewed original")
                if len(raw)!=row["bytes"] or h._digest(raw)!=row["sha256"]:
                    r.fail("Original integrity mismatch")
                im=v._image(raw)
                views={"whole":im,"crop":s.crop_image(im,boxes[row["record_id"]])}
                t=time.perf_counter()
                reference[i]={view:describe(model,image) for view,image in views.items()}
                if i in supported_ids:
                    queries["original"][i]=reference[i]
                    for condition in CONDITIONS[1:]:
                        queries[condition][i]={view:describe(model, transform(image,condition)) for view,image in views.items()}
                elapsed.append(time.perf_counter()-t)
    return {"schema":"finder-source-photo-color-stress-v1","rule":RULE,"usage":usage,
            "registry_sha256":registry_pin,"boxes_sha256":boxes_pin,"holds_sha256":holds_pin,
            "encoder_revision":h.BACKBONE_REVISION,"encoder_sha256":h.BACKBONE_SHA256,"versions":versions,
            "held_digital_records_excluded":excluded,"gallery_assets":len(rows),
            "supported_queries":len(supported),"allowed_pairs":sum(len(x) for _,x in supported),
            "no_nominal_match":no_match,"no_contrast":no_contrast,
            "comparison_rule":s.COMPARISON_RULE,"results":score(rows,supported,reference,queries),
            "total_feature_seconds":sum(elapsed),"synthetic_transforms_not_biological_variation":True,
            "same_queries_not_independent":True,"species_prediction":False,
            "training_performed":False,"scientific_validation":False,"model_eligible":False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    for name in ("registry","registry-sha256","boxes","boxes-sha256","holds","holds-sha256","weights","config"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    a=p.parse_args(argv)
    try:
        result=run(a.private_root,a.registry,a.registry_sha256,a.boxes,a.boxes_sha256,a.holds,a.holds_sha256,a.weights,a.config,a.usage)
    except (ValueError,OSError,TypeError,RuntimeError,ImportError,h.NasoFieldError,KeyError,ArithmeticError):
        print("Color stress blocked: invalid private inputs or pinned encoder.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
