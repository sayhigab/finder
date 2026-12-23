"""Deterministic metadata-only selection for the locked SWG protocol."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import zipfile

ARCHIVE_SHA256 = "2aa241381f6949e39e9a86108ad1772555a69402c684ceb703ec659b259db1f4"
COHORT_SHA256 = "d1e44c0921495ae4e1f36d92cd8d537d254f9df6941d7d67be27b129f90b6500"
MEMBER = "swg_camera_traps.bounding_boxes.with_species.json"
LABELS = {5: "ferret_badger", 12: "eurasian_wild_pig"}
NEUTRAL = {0, 1, 2}
SEED = 42
QUOTA = 8
TRAIN = 6
EXPECTED_GROUPS = 18


def rank(domain, value):
    return hashlib.sha256(json.dumps([SEED, domain, value], ensure_ascii=True,
                                     separators=(",", ":")).encode()).digest(), value


def valid_box(im, ann):
    box = ann.get("bbox")
    if not isinstance(box, list) or len(box) != 4:
        return False
    vals = [*box, im.get("width"), im.get("height")]
    if not all(type(v) in (int, float) and math.isfinite(v) for v in vals):
        return False
    x, y, w, h = box
    return (x >= 0 and y >= 0 and w >= 30 and h >= 30
            and x + w <= im["width"] + 1e-6 and y + h <= im["height"] + 1e-6)


def valid_filename(value):
    if not isinstance(value, str) or "\\" in value:
        return False
    parts = value.split("/")
    return (len(parts) >= 3 and parts[0] == "public"
            and parts[1] in {"lao", "vietnam"}
            and all(p not in {"", ".", ".."} for p in parts)
            and PurePosixPath(value).suffix.lower() == ".jpg")


def select(data):
    categories = {c["id"]: c["name"] for c in data["categories"]}
    if any(categories.get(k) != v for k, v in LABELS.items()):
        raise ValueError("Target category IDs do not match locked labels")
    images = {im["id"]: im for im in data["images"]}
    if len(images) != len(data["images"]):
        raise ValueError("Duplicate image IDs")
    annotations = defaultdict(list)
    for ann in data["annotations"]:
        if ann["image_id"] not in images or ann["category_id"] not in categories:
            raise ValueError("Unknown image or category in annotation")
        annotations[ann["image_id"]].append(ann)
    groups, categories_by_seq = defaultdict(set), defaultdict(set)
    for im in images.values():
        seq = im.get("seq_id")
        if seq:
            groups[seq].add(im.get("location"))
            categories_by_seq[seq].update(
                a["category_id"] for a in annotations[im["id"]]
                if a["category_id"] not in NEUTRAL)
    pools = defaultdict(lambda: defaultdict(list))
    for im in images.values():
        seq, group = im.get("seq_id"), im.get("location")
        aa = annotations[im["id"]]
        if not seq or not group or im.get("corrupt") is not False or len(aa) != 1:
            continue
        ann = aa[0]
        label = ann["category_id"]
        if (label not in LABELS or ann.get("sequence_level_annotation") is not False
                or groups[seq] != {group} or categories_by_seq[seq] != {label}
                or not valid_box(im, ann) or not valid_filename(im.get("file_name"))):
            continue
        pools[group, label][seq].append((im, ann))
    eligible = [g for g in {g for g, _ in pools}
                if all(len(pools[g, label]) >= QUOTA for label in LABELS)]
    eligible.sort(key=lambda g: rank("group", g))
    if len(eligible) != EXPECTED_GROUPS:
        raise ValueError(f"Expected {EXPECTED_GROUPS} eligible locations; found {len(eligible)}")
    rows = []
    for index, group in enumerate(eligible):
        for label in sorted(LABELS):
            pool = pools[group, label]
            sequences = sorted(pool, key=lambda s: rank("sequence", s))[:QUOTA]
            for j, seq in enumerate(sequences):
                im, ann = min(pool[seq], key=lambda pair: rank("frame", pair[0]["id"]))
                role = ("train" if j < TRAIN else "seen_test") if index < EXPECTED_GROUPS // 2 else "heldout_test"
                rows.append({"image_id": im["id"], "file_name": im["file_name"],
                             "group": group, "sequence": seq, "label": LABELS[label],
                             "role": role, "bbox": ann["bbox"],
                             "width": im["width"], "height": im["height"]})
    if len({r["sequence"] for r in rows}) != len(rows):
        raise ValueError("Global sequence overlap")
    if len({r["file_name"] for r in rows}) != len(rows):
        raise ValueError("Duplicate selected source paths")
    return rows


def selection_digest(rows):
    return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def summary(rows):
    return {"rows": len(rows), "groups": len({r["group"] for r in rows}),
            "role_counts": dict(Counter(r["role"] for r in rows)),
            "role_group_counts": {role: len({r["group"] for r in rows if r["role"] == role})
                                  for role in sorted({r["role"] for r in rows})},
            "selection_sha256": selection_digest(rows)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    if args.output.exists():
        p.error("Choose a new private output path")
    digest = hashlib.sha256(args.metadata.read_bytes()).hexdigest()
    if digest != ARCHIVE_SHA256:
        p.error("Metadata SHA-256 differs from the locked archive")
    with zipfile.ZipFile(args.metadata) as archive:
        data = json.loads(archive.read(MEMBER))
    rows = select(data)
    aggregate = summary(rows)
    if aggregate["selection_sha256"] != COHORT_SHA256:
        p.error("Selection digest differs from the locked cohort")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump({"metadata_sha256": digest, "seed": SEED,
                   "summary": aggregate, "selected": rows}, handle, indent=2, allow_nan=False)
    print(json.dumps(aggregate, indent=2))


if __name__ == "__main__":
    main()
