"""Independent fixed-region challenge on Nkhotakota camera traps."""
import argparse
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen
import zipfile

from PIL import Image, ImageDraw, __version__ as pillow_version
from finder_audit.core import Sample
from finder_audit.geometric_duplicates import geometric_candidates
from finder_audit.provenance import file_sha256, stable_digest
from wellington_geometry import rank, pixel_digest, transformed, exact_pixel_overlap, MAX_BYTES, MAX_PIXELS

METADATA_SHA = "5915d290527c4c565390b9c1d850a209371d8b152064aa94007bec6d2bb55671"
BASE = "https://storage.googleapis.com/public-datasets-lila/nkhotakota-camera-traps/"
LABELS = {5: "yellow_baboon", 11: "cape_bushbuck"}
REGION = (0, .9, 1, 1)
COHORT_SHA = "9011c84e1c0235e6a5008a6b81f725a867043be4b3ebcb1e48688e2debd455d1"
SOURCE_SHA = "47ee12ebfff3db4d18d658f5cc4a4f513cf2cd3fc12ce305aeb77cb54465d63c"


def select(path):
    if file_sha256(path) != METADATA_SHA:
        raise ValueError("Unexpected metadata archive")
    with zipfile.ZipFile(path) as archive:
        data = json.loads(archive.read("nkhotakota_camera_traps.json"))
    cats = {c["id"]: c["name"] for c in data["categories"]}
    if any(cats.get(k) != v for k, v in LABELS.items()):
        raise ValueError("Unexpected labels")
    annotations = defaultdict(set)
    for a in data["annotations"]:
        annotations[a["image_id"]].add(a["category_id"])
    locations = defaultdict(lambda: defaultdict(list))
    for r in data["images"]:
        labels = annotations[r["id"]]
        if len(labels) != 1 or not labels <= LABELS.keys():
            continue
        loc, timestamp, name = r["location"], r["datetime"], r["file_name"]
        if not loc or not timestamp or not re.fullmatch(r"[A-Za-z0-9_()/.-]+\.[Jj][Pp][Gg]", name):
            continue
        if any(v in ("", ".", "..") for v in name.split("/")):
            continue
        if not (type(r["width"]) is type(r["height"]) is int and
                min(r["width"], r["height"]) >= 512 and r["width"] * r["height"] <= MAX_PIXELS):
            continue
        day = datetime.fromisoformat(timestamp).date().isoformat()
        c = next(iter(labels))
        locations[loc][c].append(dict(id=r["id"], file_name=name, location=loc,
                                      day=day, category=c, width=r["width"], height=r["height"]))
    rows = []
    for loc in sorted(locations, key=lambda k: rank("location", k)):
        chosen, days = [], set()
        for c in LABELS:
            n = 0
            for row in sorted(locations[loc][c], key=lambda r: rank("image", r["id"])):
                if row["day"] in days:
                    continue
                chosen.append(row)
                days.add(row["day"])
                n += 1
                if n == 2:
                    break
            if n != 2:
                break
        if len(chosen) == 4:
            rows.extend(chosen)
        if len(rows) == 48:
            break
    if len(rows) != 48 or len({r["file_name"] for r in rows}) != 48:
        raise ValueError("Insufficient unique fixed-cohort sources")
    return rows


def inspect_primary(im, row):
    status = im.format
    if im.format == "MPO":
        entries = im.mpinfo.get(45058, [])
        if im.n_frames != 2 or len(entries) != 2:
            raise ValueError("Ambiguous MPO")
        primary, auxiliary = (e["Attribute"] for e in entries)
        if not (primary["RepresentativeImageFlag"] and
                primary["MPType"] == "Baseline MP Primary Image" and
                not auxiliary["RepresentativeImageFlag"] and
                auxiliary["MPType"].startswith("Large Thumbnail")):
            raise ValueError("Ambiguous MPO primary declaration")
        # The declared thumbnail can be unreadable; the primary must decode
        # normally. The geometry engine reads only that primary raster.
        status = "MPO_primary"
    elif im.format != "JPEG" or getattr(im, "n_frames", 1) != 1:
        raise ValueError("Unexpected source format")
    if im.size != (row["width"], row["height"]) or im.getexif().get(274,1) != 1:
        raise ValueError("Raster mismatch")
    return status, pixel_digest(im.convert("RGB"))


def fetch(args):
    i, row, work = args
    path = work / f"source-{i:03d}.jpg"
    if not path.exists():
        with urlopen(BASE + quote(row["file_name"]), timeout=45) as response:
            data = response.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("Oversized source")
        path.write_bytes(data)
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("Oversized local source")
    with Image.open(path) as im:
        status, digest = inspect_primary(im, row)
        return path, file_sha256(path), digest



def materialize(metadata, work):
    rows = select(metadata)
    if stable_digest(rows) != COHORT_SHA:
        raise ValueError("Changed fixed cohort")
    work.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        files = list(pool.map(fetch, ((i, r, work) for i, r in enumerate(rows, 1))))
    if len({f[2] for f in files}) != 48:
        raise ValueError("Duplicate decoded source pixels")
    inventory = {"cohort_sha256": stable_digest(rows),
                 "ordered_source_sha256_digest": stable_digest([f[1] for f in files])}
    if inventory["ordered_source_sha256_digest"] != SOURCE_SHA:
        raise ValueError("Changed fixed source bytes")
    formats = Counter()
    for path, _, _ in files:
        with Image.open(path) as im:
            formats[im.format] += 1
    inventory["source_format_counts"] = dict(formats)
    lock = work / "inventory.json"
    if lock.exists() and json.loads(lock.read_text()) != inventory:
        raise ValueError("Changed source inventory")
    lock.write_text(json.dumps(inventory, indent=2))
    # Contact sheet for pre-score review, kept private.
    sheet = Image.new("RGB", (960, 12 * 175), "white")
    draw = ImageDraw.Draw(sheet)
    for i, (path, _, _) in enumerate(files):
        with Image.open(path) as im:
            thumb = im.copy()
            thumb.thumbnail((236, 150))
            x, y = (i % 4) * 240, (i // 4) * 175
            sheet.paste(thumb, (x, y))
            draw.text((x, y + 151), str(i + 1), fill="black")
    sheet.save(work / "layout.jpg")
    return rows, files, inventory


def evaluate(rows, files, inventory, work):
    import cv2
    refs, queries = [], []
    for i, (r, (path, _, _)) in enumerate(zip(rows, files), 1):
        group, event = f"location-{(i-1)//4+1:02d}", f"day-{i:03d}"
        refs.append(Sample(path, "source", "train", group, event, (0,0,r["width"],r["height"])))
        qpath = work / f"query-{i:03d}.jpg"
        with Image.open(path) as im:
            q, options = transformed(im.convert("RGB"), "half_jpeg25")
            q.save(qpath, **options)
            queries.append(Sample(qpath, "source", "test", group, event, (0,0,*q.size)))
    positive = {(i, 48+i) for i in range(1,49)}
    within = {(i,48+j) for i,a in enumerate(refs,1) for j,b in enumerate(queries,1)
              if a.group == b.group and i != j}
    across = {(i,48+j) for i,a in enumerate(refs,1) for j,b in enumerate(queries,1) if a.group != b.group}
    support = {"known_copy":positive, "other_source_within_location":within, "other_source_across_location":across}
    edges, results = {}, {}
    for mode, regions in (("full_image", ()), ("exclude_bottom_decile", (REGION,))):
        run = geometric_candidates(refs+queries, max_pairs=100_000, max_matches=100_000, exclude_regions=regions)
        if not run["search_complete"] or run["processed_pairs"] != 2304:
            raise ValueError("Incomplete scan")
        found = {(r["first_sample"], r["second_sample"]) for r in run.pop("candidates")}
        if len(found) != run["candidate_count"] or not found <= positive|within|across:
            raise ValueError("Invalid pair set")
        edges[mode] = found
        results[mode] = {"search":run, **{k:{"pairs":len(v), "returned":len(v&found)} for k,v in support.items()}}
    a,b = edges["full_image"], edges["exclude_bottom_decile"]
    changes = {k: {"retained":len(v&a&b), "added":len(v&(b-a)), "removed":len(v&(a-b))}
               for k,v in support.items()}
    if stable_digest([file_sha256(f[0]) for f in files]) != inventory["ordered_source_sha256_digest"]:
        raise ValueError("Source bytes changed")
    return {"scope":"independent_nkhotakota_fixed_footer_challenge", "metadata_sha256":METADATA_SHA,
            **inventory, "sources":48, "location_keys":12, "source_pixel_duplicates":0,
            "transform":"half_jpeg25", "exact_pixel_overlap":exact_pixel_overlap(refs,queries),
            "versions":{"opencv":cv2.__version__, "Pillow":pillow_version},
            "results":results, "paired_changes":changes}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--metadata", type=Path, required=True)
    p.add_argument("--work", type=Path, required=True)
    p.add_argument("--output", type=Path, help="Omit to prepare and review the layout before scoring.")
    args = p.parse_args()
    rows, files, inventory = materialize(args.metadata, args.work)
    print(inventory)
    if args.output:
        result = evaluate(rows, files, inventory, args.work)
        with args.output.open("x", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
            f.write("\n")
