"""Materialize only the locked WCS photo cohort and screen cross-split leakage."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote
from urllib.request import urlopen

from PIL import Image
from finder_audit.near_duplicates import perceptual_candidates
from finder_audit.geometric_duplicates import geometric_candidates
from species_pilot_selection import digest, safe_path, KNOWN, UNKNOWN

SELECTED_SHA256 = "0cd1031523bb9e2ef014f45b36b114f61558a2b74a388dca2ea2631a6f95a594"
BASE = "https://storage.googleapis.com/public-datasets-lila/wcs-unzipped/"
MAX_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 40_000_000


def load_selection(path):
    if digest(path) != SELECTED_SHA256:
        raise ValueError("Selection SHA-256 mismatch")
    rows = json.loads(path.read_text())
    expected = {(split, label): count for split, count in (("train", 40), ("val", 6), ("test", 9))
                for label in KNOWN}
    for split, labels in UNKNOWN.items():
        expected.update({(split, label): 10 for label in labels})
        expected[(split, "empty")] = 20
    if Counter((r["split"], r["label"]) for r in rows) != expected:
        raise ValueError("Selection quotas differ")
    return rows


def fetch_one(task, *, base=BASE):
    ordinal, row, target = task
    if not safe_path(row["path"]):
        raise ValueError(f"Unsafe path at ordinal {ordinal}")
    if row["width"] * row["height"] > MAX_PIXELS:
        raise ValueError(f"Image too large at ordinal {ordinal}")
    try:
        if not target.exists():
            with urlopen(base + quote(row["path"], safe="/"), timeout=40) as stream:
                if not stream.geturl().startswith(base):
                    raise ValueError("Unexpected redirect")
                data = stream.read(MAX_BYTES + 1)
                if not data or len(data) > MAX_BYTES:
                    raise ValueError("Invalid download byte count")
            temporary = target.with_suffix(".part")
            temporary.write_bytes(data)
            # Validate before promoting the file.
            inspect_image(temporary, row)
            temporary.replace(target)
        return inspect_image(target, row)
    except Exception as exc:
        raise ValueError(f"Media verification failed at ordinal {ordinal}: {type(exc).__name__}") from None


def inspect_image(path, row):
    if not 0 < path.stat().st_size <= MAX_BYTES:
        raise ValueError("Invalid file size")
    with Image.open(path) as im:
        if im.format not in {"JPEG", "PNG", "MPO"} or im.size != (row["width"], row["height"]):
            raise ValueError("Unexpected format or dimensions")
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("Image too large")
        rgb = im.convert("RGB")
        pixels = hashlib.sha256(f"{im.width}x{im.height}:".encode() + rgb.tobytes()).hexdigest()
    return {"file_sha256": digest(path), "pixel_sha256": pixels}


def cross_split_exact(rows, hashes, key):
    groups = defaultdict(list)
    for i, h in enumerate(hashes):
        groups[h[key]].append(i)
    return sum(len({rows[i]["split"] for i in group}) > 1 for group in groups.values())


def materialize(selection, output):
    rows = load_selection(selection)
    output.mkdir(parents=True, exist_ok=True)
    photos = output / "photos"
    photos.mkdir(exist_ok=True)
    paths = [photos / f"{i:04d}.jpg" for i in range(1, len(rows)+1)]
    tasks = [(i, row, path) for i, (row, path) in enumerate(zip(rows, paths), 1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        hashes = list(pool.map(fetch_one, tasks))
    samples = [SimpleNamespace(path=p, split=r["split"]) for p, r in zip(paths, rows)]
    n_cross = sum(rows[i]["split"] != rows[j]["split"]
                  for i in range(len(rows)) for j in range(i))
    exact = {key: cross_split_exact(rows, hashes, key) for key in ("file_sha256", "pixel_sha256")}
    if any(exact.values()):
        raise ValueError("Cross-split exact duplicate group; stop before fitting")
    dhash = perceptual_candidates(samples, threshold=6, max_matches=n_cross, rank_secondary=True)
    geometry = geometric_candidates(samples, max_pairs=n_cross, max_matches=n_cross)
    if not dhash["search_complete"] or not geometry["search_complete"]:
        raise ValueError("Cross-split candidate search incomplete")
    pairs = sorted({(p["first_sample"], p["second_sample"])
                    for result in (dhash, geometry) for p in result["candidates"]})
    private = {"hashes": hashes, "dhash": dhash, "geometry": geometry,
               "pairs": pairs, "selection_sha256": SELECTED_SHA256}
    details = output / "private-preflight.json"
    details.write_text(json.dumps(private, sort_keys=True, indent=2)+"\n")
    summary = {"selection_sha256": SELECTED_SHA256, "photos": len(rows),
               "cross_split_pairs": n_cross, "exact_duplicate_groups": exact,
               "dhash_candidates": dhash["candidate_count"],
               "geometry_candidates": geometry["candidate_count"],
               "candidate_union": len(pairs), "search_complete": True,
               "private_preflight_sha256": digest(details),
               "status": "private_visual_review_required"}
    (output / "summary.json").write_text(json.dumps(summary, sort_keys=True, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    materialize(args.selection, args.output)
