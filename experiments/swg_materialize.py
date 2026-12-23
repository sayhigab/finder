"""Fetch only the pinned SWG cohort; never produce a manifest on failed preflight."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from http.client import HTTPException
from io import BytesIO, StringIO
import json
import math
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

from PIL import Image

from swg_selection import ARCHIVE_SHA256, COHORT_SHA256, selection_digest, valid_filename

BASE = "https://storage.googleapis.com/public-datasets-lila/swg-camera-traps/"
MAX_BYTES = 20_000_000
EXPECTED = {"train": 108, "seen_test": 36, "heldout_test": 144}


def validate_selection(metadata, selection):
    if hashlib.sha256(metadata.read_bytes()).hexdigest() != ARCHIVE_SHA256:
        raise ValueError("Metadata archive differs from protocol")
    data = json.loads(selection.read_text(encoding="utf-8"))
    rows = data["selected"]
    if data.get("metadata_sha256") != ARCHIVE_SHA256 or selection_digest(rows) != COHORT_SHA256:
        raise ValueError("Selection differs from the pinned SWG cohort")
    if Counter(r["role"] for r in rows) != EXPECTED:
        raise ValueError("Role support differs from protocol")
    return rows


def fetch_bytes(filename):
    if not valid_filename(filename):
        raise ValueError("invalid_source_path")
    url = BASE + quote(filename, safe="/")
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                if response.geturl() != url:
                    raise ValueError("unexpected_redirect")
                raw = response.read(MAX_BYTES + 1)
            if len(raw) > MAX_BYTES:
                raise ValueError("download_limit")
            return raw
        except (HTTPError, URLError, TimeoutError, OSError, HTTPException) as exc:
            if isinstance(exc, HTTPError) and exc.code not in (408, 429, 500, 502, 503, 504):
                raise
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def inspect_image(raw, row):
    with Image.open(BytesIO(raw)) as source:
        source_format = source.format
        if source_format not in {"JPEG", "MPO"}:
            raise ValueError("unexpected_format")
        if source_format == "MPO":
            # Some SWG .jpg sources are multi-picture JPEGs with a small auxiliary
            # image. Only the primary frame is compatible with the locked image
            # dimensions. Never accept an ambiguous same-size alternate frame.
            if source.n_frames != 2:
                raise ValueError("ambiguous_mpo")
            primary = source.size
            source.seek(1)
            if not all(a < b for a, b in zip(source.size, primary)):
                raise ValueError("ambiguous_mpo")
            source.seek(0)
        if source.size != (row["width"], row["height"]):
            raise ValueError("dimensions_differ")
        decoded = source.convert("RGB")
        digest = hashlib.sha256(str(decoded.size).encode() + decoded.tobytes()).hexdigest()
    x, y, w, h = row["bbox"]
    box = (math.floor(x), math.floor(y), min(row["width"], math.ceil(x+w)),
           min(row["height"], math.ceil(y+h)))
    if not (0 <= box[0] < box[2] <= row["width"] and 0 <= box[1] < box[3] <= row["height"]):
        raise ValueError("invalid_box")
    return digest, box, source_format


def materialize_one(index, row, output, fetch=fetch_bytes):
    try:
        raw = fetch(row["file_name"])
        if len(raw) > MAX_BYTES:
            raise ValueError("download_limit")
        pixels, box, source_format = inspect_image(raw, row)
        name = f"images/{index:04}.jpg"
        (output / name).write_bytes(raw)
        return {"ordinal": index, "record": row, "image": name, "bbox": box,
                "raw_sha256": hashlib.sha256(raw).hexdigest(), "decoded_sha256": pixels,
                "bytes": len(raw), "source_format": source_format}
    except HTTPError as exc:
        return {"ordinal": index, "failure": f"http_{exc.code}"}
    except ValueError as exc:
        # Only our fixed error codes, never a raw exception or source path.
        code = str(exc)
        return {"ordinal": index, "failure": code if code in {
            "invalid_source_path", "unexpected_redirect", "download_limit",
            "unexpected_format", "ambiguous_mpo", "dimensions_differ", "invalid_box"} else "invalid_data"}
    except (OSError, HTTPException, Image.DecompressionBombError):
        return {"ordinal": index, "failure": "download_or_decode_failure"}


def summarize(items):
    successes = [item for item in items if "failure" not in item]
    duplicate_sets = defaultdict(list)
    for item in successes:
        duplicate_sets[item["decoded_sha256"]].append(item["ordinal"])
    duplicates = [ordinals for ordinals in duplicate_sets.values() if len(ordinals) > 1]
    failures = Counter(item["failure"] for item in items if "failure" in item)
    counts = Counter(item["record"]["role"] for item in successes)
    complete = not failures and not duplicates and counts == EXPECTED
    return {"cohort_sha256": COHORT_SHA256, "expected_counts": EXPECTED,
            "materialized_counts": dict(counts), "failure_counts": dict(failures),
            "exact_duplicate_groups": len(duplicates),
            "exact_duplicate_images": sum(len(group) for group in duplicates),
            "downloaded_bytes": sum(item["bytes"] for item in successes),
            "source_format_counts": dict(Counter(item["source_format"] for item in successes)),
            "complete_support": complete}


def manifest_text(items):
    aliases = {}
    for item in items:
        row = item["record"]
        role = "holdout" if row["role"] == "heldout_test" else "known"
        if row["group"] not in aliases:
            number = 1 + sum(alias.startswith(role + "-") for alias in aliases.values())
            aliases[row["group"]] = f"{role}-{number:02}"
    handle = StringIO(newline="")
    writer = csv.writer(handle)
    writer.writerow(["image", "label", "split", "group", "sequence", "x0", "y0", "x1", "y1"])
    for item in items:
        row = item["record"]
        writer.writerow([item["image"], row["label"],
                         "train" if row["role"] == "train" else "test",
                         aliases[row["group"]], f"event-{item['ordinal']:04}", *item["bbox"]])
    return handle.getvalue().encode("utf-8")


def write_manifest(output, items):
    payload = manifest_text(items)
    with (output / "manifest.csv").open("xb") as handle:
        handle.write(payload)
    return hashlib.sha256(payload).hexdigest()


def verify_materialized(output):
    """Recheck bytes, cohort, manifest and exact pixel uniqueness before inference."""
    preflight = json.loads((output / "preflight.json").read_text(encoding="utf-8"))
    if preflight.get("complete_support") is not True or preflight.get("cohort_sha256") != COHORT_SHA256:
        raise ValueError("Locked preflight incomplete")
    credits = (output / "private_credits.json").read_bytes()
    if preflight.get("credits_sha256") != hashlib.sha256(credits).hexdigest():
        raise ValueError("Private credits integrity mismatch")
    items = json.loads(credits)["items"]
    if any("failure" in item for item in items):
        raise ValueError("Failed source record")
    if selection_digest([item["record"] for item in items]) != COHORT_SHA256:
        raise ValueError("Cohort digest mismatch")
    for index, item in enumerate(items, 1):
        name = f"images/{index:04}.jpg"
        if item["ordinal"] != index or item["image"] != name:
            raise ValueError("Image ordinal mismatch")
        path = output / name
        if path.is_symlink() or not path.resolve().is_relative_to(output.resolve()):
            raise ValueError("Image path escapes dataset")
        if path.stat().st_size > MAX_BYTES:
            raise ValueError("Image exceeds download limit")
        raw = path.read_bytes()
        if len(raw) != item["bytes"] or hashlib.sha256(raw).hexdigest() != item["raw_sha256"]:
            raise ValueError("Source image integrity mismatch")
        pixels, box, source_format = inspect_image(raw, item["record"])
        if (pixels != item["decoded_sha256"] or list(box) != item["bbox"]
                or source_format != item["source_format"]):
            raise ValueError("Decoded image or bounding box mismatch")
    result = summarize(items)
    if not result["complete_support"]:
        raise ValueError("Locked support or duplicate check failed")
    if any(preflight.get(key) != value for key, value in result.items()):
        raise ValueError("Preflight summary mismatch")
    manifest = (output / "manifest.csv").read_bytes()
    if manifest != manifest_text(items) or preflight.get("manifest_sha256") != hashlib.sha256(manifest).hexdigest():
        raise ValueError("Manifest integrity mismatch")
    return preflight


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--verify-only", action="store_true",
                        help="Recheck an existing private dataset; fetch nothing")
    args = parser.parse_args()
    if args.verify_only:
        if args.metadata or args.selection:
            parser.error("--verify-only does not accept metadata or selection arguments")
        print(json.dumps(verify_materialized(args.output), indent=2))
        return
    if args.metadata is None or args.selection is None:
        parser.error("Materialization requires --metadata and --selection")
    rows = validate_selection(args.metadata, args.selection)
    args.output.mkdir(parents=True, exist_ok=False)
    (args.output / "images").mkdir()
    with ThreadPoolExecutor(max_workers=6) as pool:
        items = list(pool.map(lambda pair: materialize_one(*pair, args.output),
                              enumerate(rows, 1)))
    result = summarize(items)
    credits = args.output / "private_credits.json"
    credits.write_text(json.dumps({"source": "SWG (2021), LILA BC",
                                   "cohort_sha256": COHORT_SHA256,
                                   "items": items}, indent=2), encoding="utf-8")
    result["credits_sha256"] = hashlib.sha256(credits.read_bytes()).hexdigest()
    if result["complete_support"]:
        result["manifest_sha256"] = write_manifest(args.output, items)
    (args.output / "preflight.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["complete_support"]:
        parser.exit(2, "Locked cohort incomplete; no manifest or predictions permitted.\n")


if __name__ == "__main__":
    main()
