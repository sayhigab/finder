"""Compare fixed whole/center and generic 'fish' OWLv2 focal proposals.
Development only; no species prediction, automatic acceptance, or pixel export.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import socket
import statistics
import sys
import time
from unittest.mock import patch

from PIL import Image, ImageOps, ImageDraw

from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_components as c
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

REVISION = "2a1560802f8cf3c408fec9b809d705f56a2f7146"
FILES = {
    "config.json": "ba9df8c25a4b8461887dd0a93d9252c9cd84697fe8d49a9d8794ce409af9acb2",
    "preprocessor_config.json": "cf3e396635b797ee1a464e1b2836e98748f8edac19e89aaa2c93b55ac15b0064",
    "vocab.json": "e089ad92ba36837a0d31433e555c8f45fe601ab5c221d4f607ded32d9f7a4349",
    "merges.txt": "9fd691f7c8039210e0fced15865466c65820d09b63988b0174bfe25de299051a",
    "tokenizer_config.json": "b55cda6198e152ded427c8a9b3faf1cccf27a7fa080697a62f6ff143f511f44f",
    "special_tokens_map.json": "d6e2b9cf664efbad2d22998b8d3da986abcbeed3e0825ad33605c9401f9cf73e",
    "added_tokens.json": "e5dc0da35d20111e8ff3fdfc03682beca23d5f94ed74331bce81786b2636a24f",
    "model.safetensors": "c4a566429e6b2c015abacb53087bf673260486c369a84e626e9b09fe57ca316d",
}
RULE = "owlv2_base_patch16_fixed_fish_top1_no_threshold_development_v1"
WHOLE = (0., 0., 1000., 1000.)
CENTER = (100., 100., 900., 900.)

def box_metrics(proposal, truth):
    if proposal is None:
        return 0., 0., 0.
    a, b = proposal, truth
    intersection = max(0., min(a[2], b[2])-max(a[0], b[0])) * max(0., min(a[3], b[3])-max(a[1], b[1]))
    return (intersection/(s.area(a)+s.area(b)-intersection),
            intersection/s.area(b), s.area(a)/1_000_000)

def normalize_box(pixel_box, width, height):
    if (len(pixel_box) != 4 or not all(math.isfinite(x) for x in pixel_box)
            or width <= 0 or height <= 0):
        r.fail("Invalid proposal box")
    vals = tuple(1000 * min(dim, max(0., x))/dim for x, dim in zip(pixel_box, (width,height,width,height)))
    return vals if vals[0] < vals[2] and vals[1] < vals[3] else None

def aggregate(values):
    return {"images": len(values),
            "mean_iou": statistics.mean(x[0] for x in values),
            "median_iou": statistics.median(x[0] for x in values),
            "iou_at_least_0_5": sum(x[0] >= .5 for x in values),
            "reference_coverage_at_least_0_9": sum(x[1] >= .9 for x in values),
            "mean_reference_coverage": statistics.mean(x[1] for x in values),
            "mean_area_fraction": statistics.mean(x[2] for x in values)}

def reflect(box):
    if box is None:
        return None
    return (1000.-box[2], box[1], 1000.-box[0], box[3])

def synthetic_no_fish():
    """Four deterministic non-photographic controls with no animal content."""
    yield Image.new("RGB", (640, 360), (30, 30, 30))
    yield Image.new("RGB", (360, 640), (127, 127, 127))
    gradient = Image.new("RGB", (640, 360))
    draw = ImageDraw.Draw(gradient)
    for y in range(360):
        draw.line((0, y, 639, y), fill=(0, 40+y//3, 90+y//3))
    yield gradient
    checker = Image.new("RGB", (360, 640), (30, 70, 90))
    draw = ImageDraw.Draw(checker)
    for y in range(0, 640, 40):
        for x in range(0, 360, 40):
            if (x//40+y//40)%2:
                draw.rectangle((x,y,x+39,y+39), fill=(120,150,160))
    yield checker

def score_range(scores):
    values = [x for x in scores if x is not None]
    if any(not math.isfinite(x) or not 0 <= x <= 1 for x in values):
        r.fail("Invalid raw detector score")
    return {"inputs":len(scores), "scored":len(values),
            "minimum":min(values,default=None), "maximum":max(values,default=None),
            "median":statistics.median(values) if values else None}

def load_detector(model_dir, threads, include_score=False):
    import torch
    import transformers
    from transformers import Owlv2ForObjectDetection, Owlv2Processor
    if {p.name for p in model_dir.iterdir()} != set(FILES) or not 1 <= threads <= 8:
        r.fail("Use the exact pinned local model directory and 1–8 threads")
    for name, pin in FILES.items():
        path = model_dir/name
        if not path.is_file() or path.is_symlink():
            r.fail("Invalid local model file")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != pin:
                r.fail("Model file pin mismatch")
    torch.set_num_threads(threads)
    torch.set_num_interop_threads(1)
    processor = Owlv2Processor.from_pretrained(model_dir, local_files_only=True, use_fast=False)
    model = Owlv2ForObjectDetection.from_pretrained(
        model_dir, local_files_only=True, use_safetensors=True).eval()
    def detect(im):
        inputs = processor(text=[["fish"]], images=im, return_tensors="pt")
        with torch.inference_mode():
            result = model(**inputs)
            detections = processor.post_process_object_detection(
                result, threshold=0., target_sizes=[(im.height, im.width)])[0]
        scores = detections["scores"]
        if len(scores) == 0:
            return (None,None) if include_score else None
        index = int(scores.argmax())
        box = normalize_box(detections["boxes"][index].tolist(), im.width, im.height)
        return (box,float(scores[index])) if include_score else box
    return detect, {"torch": torch.__version__, "transformers": transformers.__version__, "threads": threads}

def _no_network(*args, **kwargs):
    raise RuntimeError("Offline development experiment")

def run(root, registry, registry_pin, boxes_file, boxes_pin, holds_file, holds_pin, usage, model_dir, threads, stress=False):
    if usage != r.USAGE or len({registry, boxes_file, holds_file}) != 3:
        r.fail("Explicit usage and distinct private manifests required")
    with v._root_fd(root) as fd:
        obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
        rows, audit = obj["rows"], obj["audit"]
        if not isinstance(audit, dict) or set(audit) != {x["record_id"] for x in rows}:
            r.fail("Invalid audit coverage")
        raw = v._private_read(fd, holds_file, rights.MAX_JSON, "rights hold")
        v._pin(raw, holds_pin, "rights hold")
        held = rights.read_holds(raw, registry_pin, rows)
        digital = c.components(rows, "digital")
        hold_components = {digital[token] for token in held}
        excluded = {token for token, component in digital.items() if component in hold_components}
        eligible = {}
        for row in rows:
            token = row["record_id"]
            if token in excluded:
                continue
            a = audit[token]
            if (a["state"] not in s.STATES or a["representative"] != token
                    or row["modality"] not in s.MODALITIES or row["taxon"]["rank"] != "species"
                    or row["taxon"]["name"] not in s.LABELS):
                continue
            if (row["rights_state"] != "verified_declared" or row["photo_credit"] is None
                    or row["license"] not in r.LICENSES or r.LICENSES[row["license"]] != row["license_url"]
                    or row["rights_evidence_url"] is None):
                r.fail("Eligible original lacks declared rights")
            eligible[token] = row
        if set((registry, boxes_file, holds_file)) & {row["file"] for row in rows}:
            r.fail("Ancillary inputs cannot be originals")
        raw = v._private_read(fd, boxes_file, r.MAX_JSON, "box manifest")
        v._pin(raw, boxes_pin, "box manifest")
        boxes = s.boxes_manifest(raw, registry_pin, eligible)
        rights.require_all_linked_gallery_held(rows, held, set(boxes))
        if not boxes:
            r.fail("No reviewed focal boxes")
        vals = {"whole": [], "center_80_percent": [], "owlv2_top_proposal": []}
        seconds = []
        absent = 0
        flipped_values, consistency, original_scores, flipped_scores, negative_scores = [], [], [], [], []
        flip_absent = negative_proposals = 0
        with patch.object(socket.socket, "connect", _no_network), patch.object(socket, "create_connection", _no_network):
            t = time.perf_counter()
            detect, versions = load_detector(model_dir, threads, include_score=True) if stress else load_detector(model_dir, threads)
            load_seconds = time.perf_counter()-t
            for token, truth in sorted(boxes.items()):
                row = eligible[token]
                raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "source original")
                if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
                    r.fail("Original bytes mismatch")
                im = v._image(raw)
                s.crop_image(im, truth) # enforce original reference geometry
                t = time.perf_counter()
                prediction = detect(im)
                seconds.append(time.perf_counter()-t)
                if stress:
                    proposal, score = prediction
                    original_scores.append(score)
                    flipped, flipped_score = detect(ImageOps.mirror(im))
                    mirrored_back = reflect(flipped)
                    flipped_scores.append(flipped_score)
                    flip_absent += mirrored_back is None
                    flipped_values.append(box_metrics(mirrored_back, truth))
                    consistency.append(box_metrics(mirrored_back, proposal)[0]
                                       if proposal is not None else 0.)
                else:
                    proposal = prediction
                absent += proposal is None
                for method, box in (("whole",WHOLE), ("center_80_percent",CENTER), ("owlv2_top_proposal",proposal)):
                    vals[method].append(box_metrics(box, truth))
            if stress:
                for im in synthetic_no_fish():
                    proposal, score = detect(im)
                    negative_proposals += proposal is not None
                    negative_scores.append(score)
    result = {"schema":"finder-focal-proposal-dev-v1", "rule":RULE, "usage":usage,
            "registry_sha256":registry_pin, "boxes_sha256":boxes_pin, "holds_sha256":holds_pin,
            "model_revision":REVISION, "model_weight_sha256":FILES["model.safetensors"],
            "prompt":"fish", "versions":versions, "held_digital_records_excluded":len(excluded),
            "methods":{k:aggregate(x) for k,x in vals.items()}, "owlv2_absent_proposals":absent,
            "load_seconds":load_seconds, "median_detection_seconds":statistics.median(seconds),
            "total_detection_seconds":sum(seconds), "automatic_acceptance":False,
            "species_prediction":False, "training_performed":False, "scientific_validation":False,
            "independence_certified":False, "model_eligible":False}
    if stress:
        orig_range = score_range(original_scores)
        neg_range = score_range(negative_scores)
        result["stress"] = {
            "rule":"horizontal_flip_all_reviewed_plus_four_synthetic_no_fish_v1",
            "paired_images":len(consistency),
            "flipped_reference":aggregate(flipped_values),
            "flipped_absent_proposals":flip_absent,
            "paired_box_iou_mean":statistics.mean(consistency),
            "paired_box_iou_median":statistics.median(consistency),
            "paired_box_iou_at_least_0_5":sum(x>=.5 for x in consistency),
            "original_raw_scores":orig_range, "flipped_raw_scores":score_range(flipped_scores),
            "synthetic_no_fish_raw_scores":neg_range,
            "synthetic_no_fish_nonempty_proposals":negative_proposals,
            "synthetic_no_fish_not_independent_photos":True,
            "raw_scores_not_calibrated":True,
            "threshold_selected":False}
    return result

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--model-dir",type=Path,required=True)
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--stress-controls",action="store_true")
    for name in ("registry","registry-sha256","boxes","boxes-sha256","holds","holds-sha256"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    a = p.parse_args(argv)
    try:
        output = run(a.private_root,a.registry,a.registry_sha256,a.boxes,a.boxes_sha256,
                     a.holds,a.holds_sha256,a.usage,a.model_dir,a.threads,stress=a.stress_controls)
    except (h.NasoFieldError, ValueError, TypeError, OSError, RuntimeError, KeyError, ImportError, ArithmeticError):
        print("Focal proposal blocked: invalid input or unavailable pinned model.",file=sys.stderr)
        return 2
    print(json.dumps(output,sort_keys=True,indent=2,allow_nan=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
