"""Fixed-group DeepFish foreground coverage controls (development only)."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import statistics
import sys
import tarfile
import time
from unittest.mock import patch
import zipfile

import numpy as np

from experiments import deepfish_presence_dev as source
from experiments import source_photo_focal_proposal as focal

SEED = b"finder-deepfish-mask-prefix-disjoint-v1\0"
ROOT = "DeepFish/Segmentation/"
SPLIT_COUNTS = {"train.csv": 310, "val.csv": 124, "test.csv": 186}
SOURCE_COUNTS = {"empty":310, "valid":310}
GROUP_COUNTS = {"empty":14, "valid":16}
RULE = "one_fixed_hash_frame_per_unused_literal_habitat_prefix_v1"


def group(habitat, stem):
    match = re.fullmatch(r"(.+)_f[0-9]+", stem)
    if not match or not habitat.isdecimal():
        raise ValueError("Unexpected habitat or frame stem")
    return habitat, match.group(1)


def read_member(archive, member, bound=source.MAX_FRAME):
    if not member.isfile() or not 0 < member.size <= bound:
        raise ValueError("Unexpected member size or type")
    with archive.extractfile(member) as handle:
        raw = handle.read(bound+1)
    if len(raw) != member.size:
        raise ValueError("Incomplete member")
    return raw


def read_rows(archive, name):
    raw = read_member(archive, archive.getmember(ROOT+name), 16*1024*1024)
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
    if not {"ID","habitats","labels","classes","frames"} <= set(reader.fieldnames or ()):
        raise ValueError("Unexpected segmentation schema")
    rows = {}
    for row in reader:
        label, habitat = row["classes"], row["habitats"]
        id_ = row["ID"].lstrip("/")
        parts = PurePosixPath(id_).parts
        if (len(parts)!=2 or parts[0]!=label or label not in SOURCE_COUNTS
                or id_ != "/".join(parts) or id_ in rows or not habitat.isdecimal()
                or row["labels"] != ("1" if label=="valid" else "0")):
            raise ValueError("Invalid segmentation CSV row")
        rows[id_] = row
    return rows


def index_masks(archive, prior):
    master = read_rows(archive, "segmentation.csv")
    merged = {}
    for name, expected in SPLIT_COUNTS.items():
        rows = read_rows(archive, name)
        if len(rows)!=expected or set(rows)&set(merged):
            raise ValueError("Invalid segmentation split")
        merged.update(rows)
    if master != merged or Counter(r["classes"] for r in master.values()) != SOURCE_COUNTS:
        raise ValueError("Segmentation master and split labels disagree")
    if len({r["habitats"] for r in master.values()}) != 19:
        raise ValueError("Unexpected habitat coverage")
    images = {m.name for m in archive.getmembers() if m.isfile() and m.name.startswith(ROOT+"images/")}
    masks = {m.name for m in archive.getmembers() if m.isfile() and m.name.startswith(ROOT+"masks/")}
    if images != {ROOT+"images/"+k+".jpg" for k in master} or masks != {ROOT+"masks/"+k+".png" for k in master}:
        raise ValueError("Segmentation image/mask inventory mismatch")
    used_groups = {group(h, PurePosixPath(m.name).stem) for (h,_),m in prior.items()}
    candidates = {}
    remaining_counts = Counter()
    for id_, row in master.items():
        key = group(row["habitats"], PurePosixPath(id_).name)
        if key in used_groups:
            continue
        remaining_counts[row["classes"]] += 1
        rank = hashlib.sha256(SEED+id_.encode("utf-8")).digest(), id_
        if key not in candidates or rank < candidates[key][0]:
            candidates[key] = rank, row
    selected = {rank[1]:row for rank,row in candidates.values()}
    if Counter(r["classes"] for r in selected.values()) != GROUP_COUNTS:
        raise ValueError("Unexpected disjoint prefix group support")
    return selected, dict(remaining_counts)


def decode_pair(image_raw, mask_raw, label):
    im = focal.v._image(image_raw)
    mask = focal.v._image(mask_raw, mask=True)
    arr = np.asarray(mask)
    if im.size != mask.size or not set(np.unique(arr)).issubset({0,255}):
        raise ValueError("Mask shape or binary encoding mismatch")
    foreground = arr == 255
    if bool(foreground.any()) != (label == "valid"):
        raise ValueError("Foreground contradicts published label")
    return im, foreground


def coverage(box, foreground):
    yy, xx = np.nonzero(foreground)
    if not len(xx):
        raise ValueError("No foreground in positive mask")
    height,width = foreground.shape
    truth = (1000*int(xx.min())/width, 1000*int(yy.min())/height,
             1000*(int(xx.max())+1)/width, 1000*(int(yy.max())+1)/height)
    iou, _, area = focal.box_metrics(box, truth)
    if box is None:
        return iou, 0., area
    x = 1000*(xx+.5)/width
    y = 1000*(yy+.5)/height
    inside = (x>=box[0])&(x<box[2])&(y>=box[1])&(y<box[3])
    return iou, float(inside.mean()), area


def summarize(values):
    return {"images":len(values), "mean_union_bbox_iou":statistics.mean(v[0] for v in values),
            "median_union_bbox_iou":statistics.median(v[0] for v in values),
            "iou_at_least_0_5":sum(v[0]>=.5 for v in values),
            "mean_foreground_coverage":statistics.mean(v[1] for v in values),
            "foreground_coverage_at_least_0_9":sum(v[1]>=.9 for v in values),
            "mean_proposal_area_fraction":statistics.mean(v[2] for v in values)}


def acquire(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        source.verify_archive(stream)
        with tarfile.open(fileobj=stream,mode="r:") as archive:
            prior,*_ = source.index_archive(archive)
            selected, counts = index_masks(archive,prior)
            digests = {hashlib.sha256(read_member(archive,m)).digest() for m in prior.values()}
            if len(digests)!=len(prior):
                raise ValueError("Prior selected frame duplicate")
            records = []
            for id_,row in sorted(selected.items()):
                image = read_member(archive,archive.getmember(ROOT+"images/"+id_+".jpg"))
                mask = read_member(archive,archive.getmember(ROOT+"masks/"+id_+".png"))
                digest = hashlib.sha256(image).digest()
                if digest in digests:
                    raise ValueError("Selected image exact duplicate")
                digests.add(digest)
                # Decode all before any model calls; fail rather than replace.
                decode_pair(image,mask,row["classes"])
                records.append((id_,row,image,mask))
    return records, counts


def write_private_snapshot(destination, records, counts):
    # Keep the licensed originals out of the source repository and
    # require an owner-only destination directory.
    parent = destination.parent.resolve(strict=True)
    repo = Path(__file__).resolve().parents[1]
    if parent.is_relative_to(repo) or not parent.is_dir() or parent.stat().st_mode & 0o077:
        raise ValueError("Snapshot requires owner-only directory outside repository")
    destination = parent / destination.name
    fd = os.open(destination, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as stream, zipfile.ZipFile(stream,"w",compression=zipfile.ZIP_STORED) as archive:
        manifest = {"source_sha256":source.ARCHIVE_SHA,"source_revision":source.REVISION,
                    "source_license":"CC-BY-4.0","source_attribution":"Saleh et al. (2020), DOI 10.1038/s41598-020-71639-x",
                    "rule":RULE,"usage":focal.r.USAGE,"remaining_counts":counts,"records":[]}
        for i,(id_,row,image,mask) in enumerate(records):
            p,q = f"frame-{i:02d}.jpg",f"mask-{i:02d}.png"
            archive.writestr(p,image)
            archive.writestr(q,mask)
            manifest["records"].append({"original_id":id_,"row":row,"image":p,"mask":q,
                "image_bytes":len(image),"mask_bytes":len(mask),
                "image_sha256":hashlib.sha256(image).hexdigest(),
                "mask_sha256":hashlib.sha256(mask).hexdigest()})
        archive.writestr("manifest.json",json.dumps(manifest,sort_keys=True,indent=2))


def score(records, counts, model_dir, threads):
    metrics = {"whole":[],"center_80_percent":[],"owlv2_top_proposal":[]}
    scores = {"valid":[],"empty":[]}
    proposals = Counter()
    seconds = []
    with patch.object(socket.socket,"connect",focal._no_network),patch.object(socket,"create_connection",focal._no_network):
        detector,versions = focal.load_detector(model_dir,threads,include_score=True)
        for _,row,image,mask in records:
            label = row["classes"]
            im, foreground = decode_pair(image, mask, label)
            t = time.perf_counter()
            box, raw_score = detector(im)
            seconds.append(time.perf_counter()-t)
            scores[label].append(raw_score)
            proposals[label] += box is not None
            if label=="valid":
                for name,proposal in (("whole",focal.WHOLE),("center_80_percent",focal.CENTER),("owlv2_top_proposal",box)):
                    metrics[name].append(coverage(proposal,foreground))
    return {"schema":"finder-deepfish-mask-dev-v1","rule":RULE,"usage":focal.r.USAGE,
            "source_revision":source.REVISION,"source_sha256":source.ARCHIVE_SHA,
            "source_license":"CC-BY-4.0","remaining_frame_counts":counts,
            "selected_prefix_groups":GROUP_COUNTS,"exact_selected_image_duplicates":0,
            "prior_selected_prefix_overlap":0,"model_revision":focal.REVISION,
            "model_weight_sha256":focal.FILES["model.safetensors"],"prompt":"fish","versions":versions,
            "positive_mask_metrics":{name:summarize(v) for name,v in metrics.items()},
            "nonempty_proposals":dict(proposals),"raw_scores":{k:focal.score_range(v) for k,v in scores.items()},
            "median_detection_seconds":statistics.median(seconds),
            "union_mask_not_individual":True,"source_labels_and_masks_not_independently_reviewed":True,
            "event_independence_certified":False,"pretraining_overlap_excluded":False,
            "threshold_selected":False,"raw_scores_not_calibrated":True,"training_performed":False,
            "species_prediction":False,"scientific_validation":False,"model_eligible":False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--model-dir",type=Path,required=True)
    p.add_argument("--threads",type=int,default=4)
    p.add_argument("--snapshot",type=Path,required=True)
    p.add_argument("--usage",choices=[focal.r.USAGE],required=True)
    args = p.parse_args(argv)
    try:
        records,counts = acquire(args.archive)
        write_private_snapshot(args.snapshot,records,counts)
        result = score(records,counts,args.model_dir,args.threads)
    except (ValueError,OSError,KeyError,TypeError,RuntimeError,ImportError,tarfile.TarError,
            focal.h.NasoFieldError,ArithmeticError):
        print("DeepFish mask control blocked: source gate or pinned model unavailable.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
