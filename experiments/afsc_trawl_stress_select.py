"""Freeze AFSC external stress pairs using metadata only; never read pixels."""
import argparse
import base64
from collections import Counter, defaultdict
import hashlib
import json
import math
import os
from pathlib import Path
import re
import urllib.parse
import urllib.request

PLAN = "603b06b99c12e8e9a499d93a1f14174d1a32b17017b5a84db118297e1f67c973"
MANIFEST = "1bbd7c7d51e0d4ea873312b29242cc8200aeecd86a14b8e9e9f8d1ea3596631f"
DOMAIN = "finder-afsc-stress-v1"
PREFIX = "RACE/MACE/salmon_pollock_object_detection/annotated_data/"
API = "https://storage.googleapis.com/storage/v1/b/nmfs_odp_afsc/o"
FISH = {"Pollock", "Salmon", "Herring", "Fish", "Shark"}
DENSITY = {"Fish Low", "Fish Med", "Fish High"}


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def order(kind, obj):
    return digest(canon([DOMAIN, kind, obj])), canon(obj)


def frame_number(name):
    m = re.fullmatch(r"frame_(\d+)\.png", name, re.I)
    if not m:
        raise ValueError("Unexpected frame name")
    return int(m.group(1))


def read_clip(obj):
    categories = {r["id"]: r["name"] for r in obj["categories"]}
    images = {r["id"]: r for r in obj["images"]}
    if len(images) != len(obj["images"]):
        raise ValueError("Repeated image ID")
    byimage = defaultdict(list)
    seen = set()
    for a in obj["annotations"]:
        if a["id"] in seen or a["image_id"] not in images or a["category_id"] not in categories:
            raise ValueError("Repeated or unlinked annotation")
        seen.add(a["id"])
        byimage[a["image_id"]].append(a)
    classes = defaultdict(list)
    frames = set()
    for i, im in images.items():
        name = im["file_name"].rsplit("/", 1)[-1]
        frame = frame_number(name)
        if frame in frames:
            raise ValueError("Repeated frame number")
        frames.add(frame)
        tags = set(im.get("cvat_tags", []))
        anns = byimage[i]
        labels = {categories[a["category_id"]] for a in anns}
        width, height = im["width"], im["height"]
        if any(type(v) is not int or v <= 0 for v in (width, height)):
            raise ValueError("Invalid image dimensions")
        boxes = []
        for a in anns:
            box = a["bbox"]
            if len(box) != 4 or not all(type(v) in (int, float) and math.isfinite(v) for v in box):
                raise ValueError("Invalid box")
            x, y, w, h = box
            if not (x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= width+1e-6 and y+h <= height+1e-6):
                raise ValueError("Invalid box geometry")
            if categories[a["category_id"]] in FISH:
                boxes.append(box)
        label = 1 if boxes and "Other" not in labels and "No Fish" not in tags else (
            0 if "No Fish" in tags and not anns and not tags & DENSITY else None)
        if label is not None:
            classes[label].append({"name": name, "frame": frame, "width": width,
                                   "height": height, "boxes": boxes, "label": label})
    return classes


def eligible_pairs(positive, empty):
    for fish in positive:
        for negative in empty:
            if abs(fish["frame"] - negative["frame"]) >= 30:
                yield fish, negative


def choose(root, plan):
    if digest(plan.read_bytes()) != PLAN:
        raise ValueError("Wrong frozen plan")
    raw = (root / "private-metadata-manifest.json").read_bytes()
    if digest(raw) != MANIFEST:
        raise ValueError("Wrong metadata manifest")
    manifest = json.loads(raw)
    if len(manifest) != 184 or len({r["clip"] for r in manifest}) != 184:
        raise ValueError("Unexpected clip count")
    clips = {}
    videos = defaultdict(list)
    tows = Counter()
    counts = Counter()
    for idx, item in enumerate(manifest):
        clip = item["clip"]
        parsed = re.fullmatch(r"(\d{4})_t(\d+)_vid(\d+)_(\d+)_(\d+)", clip)
        if not parsed:
            raise ValueError("Unexpected clip format")
        year, tow, vid, _, _ = parsed.groups()
        path = root / "private-json" / f"{idx:03d}.json"
        data = path.read_bytes()
        if len(data) != item["bytes"] or digest(data) != item["sha256"]:
            raise ValueError("Metadata bytes changed")
        labels = read_clip(json.loads(data))
        counts.update({str(k): len(v) for k, v in labels.items()})
        if not next(eligible_pairs(labels[1], labels[0]), None):
            continue
        clips[clip] = labels
        videos[(year, tow, vid)].append(clip)
        tows[(year, tow)] += 1
    if counts != {"1": 15827, "0": 1058} or len(clips) != 27 or len(videos) != 22 or sorted(tows.values()) != [1,2,3,3,7,11]:
        raise ValueError("Source support changed")
    rows = []
    selected_tows = Counter()
    gaps = []
    for video in sorted(videos, key=lambda x: order("video", x)):
        clip = min(videos[video], key=lambda x: order("clip", x))
        fish, empty = min(eligible_pairs(clips[clip][1], clips[clip][0]),
                          key=lambda pair: order("pair", [clip, pair[0]["frame"], pair[1]["frame"]]))
        gaps.append(abs(fish["frame"] - empty["frame"]))
        selected_tows[video[:2]] += 1
        for row in (empty, fish):
            rows.append({**row, "group": [*video, clip], "ordinal": len(rows)})
    if len(rows) != 44 or len({(r["group"][-1], r["name"]) for r in rows}) != 44:
        raise ValueError("Unexpected selection")
    selection = canon({"schema":"finder-afsc-private-stress-selection-v1", "plan_sha256":PLAN,
                       "metadata_manifest_sha256":MANIFEST,"rows":rows})
    aggregate = {"schema":"finder-afsc-stress-selection-v1", "plan_sha256":PLAN,
                 "metadata_manifest_sha256":MANIFEST,"private_selection_sha256":digest(selection),
                 "mixed_clips":len(clips),"selected_pairs":len(rows)//2,
                 "selected_video_proxies":len(videos),"selected_tow_proxies":len(selected_tows),
                 "pairs_per_tow_sorted":sorted(selected_tows.values()),
                 "mixed_clips_per_tow_sorted":sorted(tows.values()),
                 "frame_gap_min":min(gaps),"frame_gap_max":max(gaps),
                 "photo_pixels_accessed":False,"training_performed":False,
                 "species_validation":False,"independence_certified":False}
    return selection, aggregate


def pin_objects(selection, expected_sha):
    if digest(selection) != expected_sha:
        raise ValueError("Wrong selection bytes")
    rows = json.loads(selection)["rows"]
    if len(rows) != 44:
        raise ValueError("Unexpected selection cardinality")
    wanted = {PREFIX+r["group"][-1]+"/frames/"+r["name"]: r for r in rows}
    # List each object prefix; exact name match and generation required.
    pins = []
    for name, row in wanted.items():
        url = API + "?" + urllib.parse.urlencode({
            "prefix": name,"maxResults":10,"fields":"items(name,size,generation,md5Hash),nextPageToken"})
        with urllib.request.urlopen(url, timeout=25) as response:
            data = json.load(response)
        found = [i for i in data.get("items", []) if i["name"] == name]
        if len(found) != 1 or data.get("nextPageToken"):
            raise ValueError("Missing or ambiguous object pin")
        item = found[0]
        size = int(item["size"])
        if not 0 < size <= 32_000_000 or not item["generation"].isdigit():
            raise ValueError("Unexpected size/generation")
        if len(base64.b64decode(item["md5Hash"], validate=True)) != 16:
            raise ValueError("Invalid MD5 pin")
        pins.append({"ordinal":row["ordinal"],"object":name,"bytes":size,
                     "generation":item["generation"],"md5":item["md5Hash"]})
    raw = canon({"schema":"finder-afsc-private-object-pins-v1","selection_sha256":expected_sha,
                 "rows":pins})
    return raw, {"objects":len(pins),"bytes":sum(p["bytes"] for p in pins),
                 "private_pins_sha256":digest(raw),"private_selection_sha256":expected_sha,
                 "photo_pixels_accessed":False}


def private_write(path, raw):
    parent = path.parent.resolve()
    if any((d / ".git").exists() for d in (parent, *parent.parents)):
        raise ValueError("Private manifest cannot be written in Git")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    a = sub.add_parser("select")
    for name in ("root", "plan", "output"):
        a.add_argument(name, type=Path)
    b = sub.add_parser("pin")
    b.add_argument("selection", type=Path)
    b.add_argument("expected_sha")
    b.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "select":
        result, receipt = choose(args.root, args.plan)
    else:
        result, receipt = pin_objects(args.selection.read_bytes(), args.expected_sha)
    private_write(args.output, result)
    print(json.dumps(receipt, sort_keys=True, indent=2, allow_nan=False))
