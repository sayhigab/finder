"""Select the preregistered WCS cohort without downloading photos.

Private rows belong in runs/. Publish aggregate counts and digest only.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import zipfile

SEED = "finder-species-pilot-v1"
PINNED = {
    "species.csv": "a182fc01be825e4bd5b5166b5cc6f257fdc707638fd6cb89d46280785d904358",
    "boxes.zip": "59f5e0b7774ea35a2fd250fbdb05d493a7738602aa1450ccfbaa8d7f5147b382",
    "splits.json": "c5fda786e263ef536d338d70d9f1dade9e24998770dc97538de9eb008e825c8f",
    "full.zip": "bf5f1591fcb16c9fb7627e3cb6579fd791a9923a0ecee5d0e3d18097877a513d",
}
KNOWN = ("cuniculus paca", "dasypus novemcinctus", "eira barbara",
         "leopardus pardalis", "nasua nasua", "procyon cancrivorus")
UNKNOWN = {"val": ("dasyprocta punctata", "pecari tajacu"),
           "test": ("tapirus terrestris", "tayassu pecari")}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(stream.read()).hexdigest()


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED, *fields], separators=(",", ":"),
                                    ensure_ascii=True).encode()).hexdigest()


def read_zip(path, member):
    with zipfile.ZipFile(path) as archive:
        if archive.namelist() != [member]:
            raise ValueError("Unexpected metadata member")
        with archive.open(member) as stream:
            return json.load(stream)


def group_map(splits):
    groups = {}
    for split in ("train", "val", "test"):
        for loc in splits[split]:
            if not loc or loc in groups:
                raise ValueError("Missing or repeated location")
            groups[loc] = split
    return groups


def safe_path(value):
    p = PurePosixPath(value)
    return (not p.is_absolute() and p.as_posix() == value and
            all(part not in {".", ".."} for part in p.parts) and
            "\\" not in value and p.suffix.lower() in {".jpg", ".jpeg", ".png"} and
            p.parts[0] in {"animals", "empty"})


def valid_box(box, width, height):
    if not isinstance(box, list) or len(box) != 4 or not all(
        type(x) in (int, float) and math.isfinite(x) for x in box
    ):
        return False
    x, y, w, h = box
    return x >= 0 and y >= 0 and w > 0 and h > 0 and x+w <= width+1e-8 and y+h <= height+1e-8


def eligible_image(row, groups):
    return (bool(row["seq_id"]) and row["location"] in groups and
            row["corrupt"] is False and row["width"] > 0 and row["height"] > 0
            and safe_path(row["file_name"]))


def make_row(image, label, split, box):
    return {"image_id": image["id"], "sequence": image["seq_id"],
            "location": image["location"], "split": split, "label": label,
            "path": image["file_name"], "width": image["width"],
            "height": image["height"], "bbox": box}


def choose(rows, quota, cap):
    events = {}
    for row in rows:
        seq = row["sequence"]
        if seq not in events or rank("frame", row["image_id"]) < rank("frame", events[seq]["image_id"]):
            events[seq] = row
    locations = Counter()
    selected = []
    for row in sorted(events.values(), key=lambda r: rank("event", r["sequence"])):
        if locations[row["location"]] < cap:
            selected.append(row)
            locations[row["location"]] += 1
        if len(selected) == quota:
            break
    if len(selected) != quota:
        raise ValueError(f"Insufficient support: {len(selected)} of {quota}")
    return selected


def eligible_rows(root, wanted, include_train_empty=False):
    if any(digest(root / key) != value for key, value in PINNED.items()):
        raise ValueError("Metadata hash mismatch")
    groups = group_map(json.loads((root / "splits.json").read_text()))
    boxdata = read_zip(root / "boxes.zip", "wcs_20220205_bboxes_with_classes.json")
    box_categories = {c["id"]: c["name"] for c in boxdata["categories"]}
    boxanns = defaultdict(list)
    for ann in boxdata["annotations"]:
        boxanns[ann["image_id"]].append(ann)
    box_evidence = defaultdict(set)
    candidates = {}
    seen_box = set()
    for im in boxdata["images"]:
        iid, seq = im["id"], im["seq_id"]
        if iid in seen_box:
            raise ValueError("Repeated box image ID")
        seen_box.add(iid)
        anns = boxanns.get(iid, [])
        labels = {box_categories[a["category_id"]] for a in anns}
        for label in labels or {"missing"}:
            box_evidence[seq].add((im["location"], label))
        if not eligible_image(im, groups) or len(anns) != 1:
            continue
        ann = anns[0]
        label = box_categories[ann["category_id"]]
        if (label in wanted and ann["sequence_level_annotation"] is False and
                valid_box(ann["bbox"], im["width"], im["height"])):
            candidates[iid] = make_row(im, label, groups[im["location"]], ann["bbox"])
    del boxdata, boxanns, seen_box
    full = read_zip(root / "full.zip", "wcs_camera_traps.json")
    cats = {c["id"]: c["name"] for c in full["categories"]}
    class_labels = {}
    for ann in full["annotations"]:
        iid = ann["image_id"]
        label = cats[ann["category_id"]]
        if iid in class_labels:
            raise ValueError("Repeated class annotation")
        class_labels[iid] = label
    # Full class labels can be sequence-level. Reject any conflicting label or location.
    evidence = defaultdict(set)
    full_seen = set()
    eligible = defaultdict(list)
    box_matched = 0
    for im in full["images"]:
        iid, seq = im["id"], im["seq_id"]
        if iid in full_seen:
            raise ValueError("Repeated class image ID")
        full_seen.add(iid)
        label = class_labels.get(iid, "missing")
        evidence[seq].add((im["location"], label))
        if not eligible_image(im, groups):
            continue
        split = groups[im["location"]]
        if iid in candidates:
            row = candidates[iid]
            if row == make_row(im, label, split, row["bbox"]):
                eligible[(split, label)].append(row)
                box_matched += 1
        elif label == "empty" and (split != "train" or include_train_empty):
            eligible[(split, label)].append(make_row(im, label, split, None))
    if set(class_labels) != full_seen:
        raise ValueError("Mismatch between full annotations and image IDs")
    del full, class_labels, full_seen
    eligible = {key: [r for r in rows if
                  evidence[r["sequence"]] | box_evidence.get(r["sequence"], set())
                  == {(r["location"], r["label"])}]
                for key, rows in eligible.items()}
    return eligible, groups, box_matched


def select(root):
    wanted = set(KNOWN) | set(UNKNOWN["val"]) | set(UNKNOWN["test"])
    eligible, groups, box_matched = eligible_rows(root, wanted)
    selected = []
    availability = {}
    shortages = []
    for split in ("train", "val", "test"):
        labels = list(KNOWN)
        if split != "train":
            labels += [*UNKNOWN[split], "empty"]
        for label in labels:
            rows = eligible.get((split, label), [])
            quota = ({"train": 40, "val": 6, "test": 9}[split] if label in KNOWN
                     else 20 if label == "empty" else 10)
            availability[f"{split}/{label}"] = len({r["sequence"] for r in rows})
            try:
                selected.extend(choose(rows, quota, 3 if split == "train" else 2))
            except ValueError as exc:
                shortages.append(f"{split}/{label}: {exc}; eligible events={availability[f'{split}/{label}']}")
    if shortages:
        raise ValueError("Cohort support insufficient:\n" + "\n".join(shortages))
    for field in ("sequence", "image_id", "path"):
        if len({r[field] for r in selected}) != len(selected):
            raise ValueError(f"Repeated {field} in selected cohort")
    if any(groups[r["location"]] != r["split"] for r in selected):
        raise ValueError("Location split mismatch")
    return selected, {"eligible_events": availability, "matched_box_rows": box_matched,
                      "selected_counts": dict(Counter(f"{r['split']}/{r['label']}" for r in selected)),
                      "location_counts": {s: len({r["location"] for r in selected if r["split"] == s})
                                          for s in ("train", "val", "test")}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new private output directory")
    rows, summary = select(args.metadata)
    args.output.mkdir(parents=True)
    manifest = args.output / "selection.json"
    manifest.write_text(json.dumps(rows, sort_keys=True, indent=2) + "\n")
    summary["selection_sha256"] = digest(manifest)
    summary["source_sha256"] = PINNED
    (args.output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
