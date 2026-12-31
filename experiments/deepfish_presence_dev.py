"""Pinned DeepFish habitat-paired presence controls, development-only.

No archive extraction, species identification, threshold tuning, or image export.
One frame per published class and habitat, selected by fixed hash before scoring.
"""
import argparse
import collections
import csv
import io
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import socket
import stat
import statistics
import sys
import tarfile
import time
from unittest.mock import patch

from experiments import source_photo_focal_proposal as focal

REVISION = "6a1b1ade8b3afc5db828bcebb277fbd211972a5c"
ARCHIVE_SHA = "8acabb8a314fa8eb45fa9cc6829c84bdc127b1f8f605f2e152304e98b6dbb46c"
ARCHIVE_BYTES = 7_621_627_392
EXPECTED = {"empty": 22357, "valid": 17409}
SEED = b"finder-deepfish-habitat-paired-dev-v1\0"
RULE = "one_fixed_hash_frame_per_habitat_and_published_class_v1"
ROOT = "DeepFish"
MAX_FRAME = 20 * 1024 * 1024


def selection_key(name):
    return hashlib.sha256(SEED + name.encode("utf-8")).digest(), name


def index_archive(archive):
    seen, selected, counts, images, csv_files = set(), {}, collections.Counter(), {}, {}
    for member in archive:
        name = member.name
        parts = PurePosixPath(name).parts
        if (not parts or parts[0] != ROOT or name != "/".join(parts)
                or any(p in (".", "..") for p in parts) or "\\" in name
                or not (member.isfile() or member.isdir()) or name in seen):
            raise ValueError("Unexpected or unsafe archive member")
        seen.add(name)
        if (len(parts) == 3 and parts[1] == "Classification"
                and parts[2] in ("train.csv", "val.csv", "test.csv") and member.isfile()):
            csv_files[parts[2]] = member
        if (len(parts) != 5 or parts[1] != "Classification"
                or not member.isfile() or PurePosixPath(name).suffix.lower() not in (".jpg", ".jpeg")):
            continue
        habitat, label = parts[2:4]
        if not habitat.isdecimal() or label not in EXPECTED or not 0 < member.size <= MAX_FRAME:
            raise ValueError("Unexpected classification header")
        images[name] = label
        counts[(habitat, label)] += 1
        key = habitat, label
        if key not in selected or selection_key(name) < selection_key(selected[key].name):
            selected[key] = member
    labels = collections.Counter()
    for (_, label), count in counts.items():
        labels[label] += count
    habitats = {x[0] for x in selected}
    if dict(labels) != EXPECTED or len(habitats) != 20:
        raise ValueError("Published classification counts or habitat coverage mismatch")
    paired = {habitat for habitat in habitats
              if all((habitat, label) in selected for label in EXPECTED)}
    if not paired:
        raise ValueError("No paired habitat")
    # The source loader uses CSV labels rather than directory names. Cross-check.
    csv_counts = crosscheck_csv(archive, csv_files, images)
    return {key: value for key, value in selected.items() if key[0] in paired}, dict(labels), len(habitats), csv_counts


def crosscheck_csv(archive, files, images):
    if set(files) != {"train.csv", "val.csv", "test.csv"}:
        raise ValueError("Missing published classification split metadata")
    seen = set()
    counts = {}
    for name, member in sorted(files.items()):
        if not 0 < member.size <= 16 * 1024 * 1024:
            raise ValueError("Invalid classification CSV size")
        with archive.extractfile(member) as handle:
            rows = csv.DictReader(io.StringIO(handle.read().decode("utf-8-sig")))
        count = 0
        if not {"ID", "labels"} <= set(rows.fieldnames or ()):
            raise ValueError("Unexpected classification CSV schema")
        for row in rows:
            # The upstream loader appends .jpg to ID relative to Classification.
            relative = row["ID"].lstrip("/")
            filename = "DeepFish/Classification/" + relative + ".jpg"
            count_label = float(row["labels"])
            if not math.isfinite(count_label) or count_label < 0:
                raise ValueError("Invalid published presence label")
            label = "valid" if count_label > 0 else "empty"
            if filename not in images or filename in seen or label != images[filename]:
                raise ValueError("Published split and folder labels disagree")
            seen.add(filename)
            count += 1
        counts[name] = count
    if seen != set(images):
        raise ValueError("Published split metadata incomplete")
    return counts


def verify_archive(stream):
    s = os.fstat(stream.fileno())
    if not stat.S_ISREG(s.st_mode) or s.st_size != ARCHIVE_BYTES or s.st_mode & 0o077:
        raise ValueError("Require owner-only exact-size pinned archive")
    if hashlib.file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA:
        raise ValueError("Archive digest mismatch")
    stream.seek(0)


def summarize(scores, proposals):
    if set(scores) != set(proposals) or not scores:
        raise ValueError("Incomplete presence results")
    habitats = sorted({x[0] for x in scores})
    for habitat in habitats:
        if any((habitat, label) not in scores for label in EXPECTED):
            raise ValueError("Incomplete habitat pair")
    pos = [scores[(x, "valid")] for x in habitats]
    neg = [scores[(x, "empty")] for x in habitats]
    ranges = {label: focal.score_range([scores[(x, label)] for x in habitats])
              for label in EXPECTED}
    if any(x is None for x in pos + neg):
        raise ValueError("Unscored frame; do not silently drop")
    comparisons = [float(a > b) + 0.5 * (a == b) for a in pos for b in neg]
    return {
        "habitat_pairs": len(habitats),
        "score_ranges": ranges,
        "nonempty_proposals": {label: sum(proposals[(x, label)] for x in habitats)
                               for label in EXPECTED},
        "positive_greater_within_habitat": sum(a > b for a, b in zip(pos, neg)),
        "positive_equal_within_habitat": sum(a == b for a, b in zip(pos, neg)),
        "descriptive_pooled_pairwise_auc": statistics.mean(comparisons),
        "pooled_pair_comparisons": len(comparisons),
    }


def run(path, model_dir, threads):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        verify_archive(stream)
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            selected, counts, habitat_count, csv_counts = index_archive(archive)
            scores, proposals, seconds, digests = {}, {}, [], set()
            # Read selected originals only after the entire archive and index pass.
            # Check exact digital duplicates before any model call.
            frames = {}
            for key, member in sorted(selected.items()):
                with archive.extractfile(member) as handle:
                    raw = handle.read(MAX_FRAME + 1)
                if len(raw) != member.size:
                    raise ValueError("Archive member length mismatch")
                digest = hashlib.sha256(raw).digest()
                if digest in digests:
                    raise ValueError("Exact duplicate in selected controls")
                digests.add(digest)
                frames[key] = raw
            with patch.object(socket.socket, "connect", focal._no_network), patch.object(
                    socket, "create_connection", focal._no_network):
                detector, versions = focal.load_detector(model_dir, threads, include_score=True)
                for key, raw in sorted(frames.items()):
                    im = focal.v._image(raw)
                    t = time.perf_counter()
                    box, score = detector(im)
                    seconds.append(time.perf_counter() - t)
                    scores[key], proposals[key] = score, box is not None
    return {
        "schema": "finder-deepfish-presence-dev-v1", "rule": RULE,
        "usage": focal.r.USAGE, "source_revision": REVISION,
        "source_sha256": ARCHIVE_SHA, "source_bytes": ARCHIVE_BYTES,
        "source_license": "CC-BY-4.0", "classification_header_counts": counts,
        "classification_csv_counts": csv_counts, "total_source_habitats": habitat_count,
        "model_revision": focal.REVISION, "model_weight_sha256": focal.FILES["model.safetensors"],
        "prompt": "fish", "versions": versions, "results": summarize(scores, proposals),
        "median_detection_seconds": statistics.median(seconds), "exact_selected_duplicates": 0,
        "labels_from_published_folders_and_csv": True, "independent_visual_label_review": False,
        "event_independence_certified": False, "pretraining_overlap_excluded": False,
        "threshold_selected": False, "raw_scores_not_calibrated": True,
        "training_performed": False, "species_prediction": False,
        "scientific_validation": False, "model_eligible": False,
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--model-dir", type=Path, required=True)
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--usage", choices=[focal.r.USAGE], required=True)
    args = p.parse_args(argv)
    try:
        result = run(args.archive, args.model_dir, args.threads)
    except (ValueError, OSError, RuntimeError, ImportError, tarfile.TarError,
            focal.h.NasoFieldError, ArithmeticError):
        print("DeepFish control blocked: invalid source or unavailable pinned detector.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
