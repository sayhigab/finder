"""Bounded metadata-only COCO Camera Traps preflight.

No media are resolved, opened or downloaded. Annotation presence is not
frame-level ground truth or verified image availability.
"""
import csv
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
from io import StringIO
import json
import math
from pathlib import Path, PurePosixPath, PureWindowsPath

from .annotation_support import summarize_annotation_support

MAX_BYTES = 64 * 1024**2
MAX_ROWS = 500_000
SPLITS = ("train", "validation", "test")


def _read(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError("CCT metadata exceeds 64 MiB limit")
    return raw


def _identity(value, *, optional=False):
    # This limited profile accepts exact string identities, and legacy
    # nonnegative integer identities. Never conflate number 1 with string "1".
    if optional and value in (None, ""):
        return None
    if type(value) is str and value.strip() and value == value.strip():
        return value
    if type(value) is int and value >= 0:
        return value
    raise ValueError("CCT invalid identifier")


def _unique(rows, table):
    if not isinstance(rows, list) or len(rows) > MAX_ROWS:
        raise ValueError(f"CCT {table}: invalid table or row limit exceeded")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or "id" not in row:
            raise ValueError(f"CCT {table}: missing row identifier")
        key = _identity(row["id"])
        if key in result:
            raise ValueError(f"CCT {table}: duplicate identifier")
        result[key] = row
    return result


def _relative_reference(value):
    if (type(value) is not str or not value.strip()
            or value != value.strip() or "\\" in value):
        raise ValueError("CCT invalid file reference")
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    if posix.is_absolute() or windows.is_absolute() or windows.drive or ":" in value or ".." in posix.parts:
        raise ValueError("CCT file reference must be local relative path")
    return value


def _ordinal(value):
    if value is None:
        return None
    if type(value) is not int or value < 0:
        raise ValueError("CCT invalid frame ordinal/count")
    return value


def _plan(raw, images):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["image_id", "split"]:
        raise ValueError("CCT split plan requires image_id,split columns")
    # CSV values are strings. Refuse ambiguous numeric/string renderings.
    lookup = {str(k): k for k in images}
    if len(lookup) != len(images):
        raise ValueError("CCT ambiguous image identifiers in CSV plan")
    assignments = {}
    for n, row in enumerate(reader, 1):
        if n > MAX_ROWS or None in row or any(v is None for v in row.values()):
            raise ValueError("CCT invalid split plan row")
        key, split = row["image_id"], row["split"]
        if key not in lookup or lookup[key] in assignments or split not in SPLITS:
            raise ValueError("CCT unknown/duplicate image or unsupported split")
        assignments[lookup[key]] = split
    if set(assignments) != set(images):
        raise ValueError("CCT plan must assign every image record exactly once")
    return assignments


# Mutually exclusive outcomes, including boxes that cannot be checked fully.
BOX_STATES = ("absent", "conflicting_fields", "invalid_coordinates",
              "out_of_bounds", "invalid_dimensions", "missing_dimensions",
              "relative_without_dimensions", "valid_absolute", "valid_relative")


def _dimension_state(image):
    values = [image.get(k) for k in ("width", "height")]
    if any(v is not None and (type(v) is not int or v <= 0) for v in values):
        return "invalid"
    return "missing" if None in values else "declared"


def _box_state(annotation, image, dimension_state):
    absolute, relative = "bbox" in annotation, "bbox_relative" in annotation
    if absolute and relative:
        return "conflicting_fields"
    if not (absolute or relative):
        return "absent"
    coords = annotation["bbox_relative" if relative else "bbox"]
    if (not isinstance(coords, list) or len(coords) != 4
            or any(type(v) not in (int, float) or
                   (type(v) is float and not math.isfinite(v)) for v in coords)):
        return "invalid_coordinates"
    # Compare exact decimal representations of the decoded numeric values.
    # Avoid binary-float addition at the right/bottom boundary.
    x, y, w, h = (Fraction(str(v)) for v in coords)
    if x < 0 or y < 0 or w <= 0 or h <= 0:
        return "invalid_coordinates"
    if relative and (x+w > 1 or y+h > 1):
        return "out_of_bounds"
    if dimension_state == "invalid":
        return "invalid_dimensions"
    # Check each known absolute axis even when the other dimension is absent.
    if absolute and ((image.get("width") is not None and x+w > image["width"])
                     or (image.get("height") is not None and y+h > image["height"])):
        return "out_of_bounds"
    if dimension_state == "missing":
        return "relative_without_dimensions" if relative else "missing_dimensions"
    return "valid_relative" if relative else "valid_absolute"


def _inspect_coco_camtrap(metadata, split_plan=None):
    raw = _read(metadata)
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("CCT expected a JSON object")
    images, annotations, categories = (_unique(data.get(t), t) for t in ("images", "annotations", "categories"))
    if not images:
        raise ValueError("CCT no image metadata")
    for key, row in categories.items():
        if type(key) is not int or type(row.get("name")) is not str or not row["name"].strip():
            raise ValueError("CCT category requires nonnegative integer ID and name")
    references = Counter()
    sequences = defaultdict(list)
    locations = {}
    seq_ids = {}
    for key, row in images.items():
        references[_relative_reference(row.get("file_name"))] += 1
        loc = _identity(row.get("location"), optional=True)
        seq = _identity(row.get("seq_id"), optional=True)
        locations[key], seq_ids[key] = loc, seq
        frame, declared = (_ordinal(row.get(f)) for f in ("frame_num", "seq_num_frames"))
        if seq is not None:
            sequences[seq].append((key, loc, frame, declared))

    labels = defaultdict(set)
    annotation_scope = defaultdict(set)
    flag_counts = Counter()
    boxes = Counter()
    scoped_labels = set()
    dimensions = {key: _dimension_state(row) for key, row in images.items()}
    box_states = Counter({k: 0 for k in BOX_STATES})
    box_scopes = {level: Counter({k: 0 for k in BOX_STATES})
                  for level in ("image", "sequence", "unspecified")}
    bounded_images = set()
    explicit_bounded_images = set()
    for row in annotations.values():
        img, cat = (_identity(row.get(f)) for f in ("image_id", "category_id"))
        if img not in images or type(cat) is not int or cat not in categories:
            raise ValueError("CCT missing image/category reference")
        flag = row.get("sequence_level_annotation")
        if flag is not None and type(flag) is not bool:
            raise ValueError("CCT invalid sequence annotation flag")
        level = "sequence" if flag is True else "image" if flag is False else "unspecified"
        flag_counts[level] += 1
        annotation_scope[img].add(level)
        labels[img].add(cat)
        scoped_labels.add((img, level, cat))
        absolute, relative = "bbox" in row, "bbox_relative" in row
        boxes["both" if absolute and relative else "absolute" if absolute else "relative" if relative else "absent"] += 1
        state = _box_state(row, images[img], dimensions[img])
        box_states[state] += 1
        box_scopes[level][state] += 1
        if state in ("valid_absolute", "valid_relative"):
            bounded_images.add(img)
            if level == "image":
                explicit_bounded_images.add(img)

    sequence_summary = Counter()
    ordinal_conventions = Counter({"complete_zero_based": 0, "complete_one_based": 0,
                                   "complete_neither": 0, "not_comparable": 0})
    for rows in sequences.values():
        loc = {r[1] for r in rows if r[1] is not None}
        frames = [r[2] for r in rows if r[2] is not None]
        declared = {r[3] for r in rows if r[3] is not None}
        sequence_summary["multiple_locations"] += len(loc)>1
        sequence_summary["incomplete_locations"] += any(r[1] is None for r in rows)
        sequence_summary["missing_frame_ordinals"] += len(frames)!=len(rows)
        sequence_summary["duplicate_frame_ordinals"] += len(frames)!=len(set(frames))
        sequence_summary["missing_declared_counts"] += any(r[3] is None for r in rows)
        sequence_summary["inconsistent_declared_counts"] += len(declared)>1
        sequence_summary["declared_count_differs_from_records"] += len(declared)==1 and next(iter(declared))!=len(rows)
        sequence_summary["out_of_range_ordinals"] += len(declared)==1 and any(f>=next(iter(declared)) for f in frames)
        # The CCT convention is zero-based. Also diagnose complete one-based
        # sequences as a distinct convention, never rewrite a source ordinal.
        if (len(declared) != 1 or any(r[3] is None for r in rows)
                or len(frames) != len(rows) or next(iter(declared)) != len(rows)):
            ordinal_conventions["not_comparable"] += 1
        elif len(set(frames)) == len(rows) and min(frames) == 0 and max(frames) == len(rows)-1:
            ordinal_conventions["complete_zero_based"] += 1
        elif len(set(frames)) == len(rows) and min(frames) == 1 and max(frames) == len(rows):
            ordinal_conventions["complete_one_based"] += 1
        else:
            ordinal_conventions["complete_neither"] += 1
    result = {
        "schema_version": 1, "dataset_format": "COCO Camera Traps",
        "scope": "local_metadata_preflight_only",
        "source_sha256": {"metadata": hashlib.sha256(raw).hexdigest()},
        "counts": {
            "image_records": len(images), "annotation_records": len(annotations), "category_records": len(categories),
            "locations": len({v for v in locations.values() if v is not None}),
            "sequences": len(sequences),
            "images_without_location": sum(v is None for v in locations.values()),
            "images_without_sequence": sum(v is None for v in seq_ids.values()),
            "repeated_file_references": sum(v>1 for v in references.values()),
            "images_without_annotations": len(images)-len(labels),
            "images_with_multiple_category_ids": sum(len(v)>1 for v in labels.values()),
            "images_with_sequence_level_annotations": sum("sequence" in v for v in annotation_scope.values()),
            "images_with_unspecified_annotation_scope": sum("unspecified" in v for v in annotation_scope.values()),
        },
        "annotation_scope_counts": dict(flag_counts), "box_field_presence": dict(boxes),
        "box_geometry": {
            "image_dimensions": {k: sum(v == k for v in dimensions.values())
                                 for k in ("declared", "missing", "invalid")},
            "annotation_states": dict(box_states),
            "states_by_annotation_scope": {k: dict(v) for k, v in box_scopes.items()},
            "images_with_bounded_boxes": len(bounded_images),
            "images_with_explicit_image_level_bounded_boxes": len(explicit_bounded_images),
        },
        "sequence_diagnostics": dict(sequence_summary),
        "complete_sequence_ordinal_conventions": dict(ordinal_conventions),
        "split_plan": None,
        "limitations": [
            "Image records are not proof that corresponding files exist or may be accessed.",
            "Sequence-level labels are not verified frame-level ground truth.",
            "Box geometry is checked against declared dimensions or normalized bounds only; no boxes or labels inferred, no image suitability or annotation accuracy established.",
            "No image bytes or model accessed; file references and external resources never dereferenced.",
            "Location and sequence IDs are declared metadata only; missing IDs can hide dependencies.",
        ],
    }
    plan = None
    if split_plan is not None:
        plan_raw = _read(split_plan)
        plan = _plan(plan_raw, images)
        result["source_sha256"]["splits"] = hashlib.sha256(plan_raw).hexdigest()
        loc_parts, seq_parts, ref_parts = (defaultdict(set) for _ in range(3))
        split_counts = {s: Counter() for s in SPLITS}
        for key, split in plan.items():
            summary = split_counts[split]
            summary["image_records"] += 1
            summary["images_without_location"] += locations[key] is None
            summary["images_without_sequence"] += seq_ids[key] is None
            summary["images_with_sequence_level_annotations"] += "sequence" in annotation_scope.get(key, set())
            for value, index in ((locations[key], loc_parts), (seq_ids[key], seq_parts),
                                 (images[key]["file_name"], ref_parts)):
                if value is not None:
                    index[value].add(split)
        crossing = {s for s, parts in seq_parts.items() if len(parts)>1}
        result["split_plan"] = {
            "assignment_scope": "image_records", "split_summary": {s: dict(v) for s,v in split_counts.items()},
            "missing_splits": [s for s in SPLITS if not split_counts[s]],
            "cross_split_location_ids": sum(len(v)>1 for v in loc_parts.values()),
            "cross_split_sequence_ids": len(crossing),
            "image_records_in_cross_split_sequences": sum(len(sequences[s]) for s in crossing),
            "cross_split_exact_file_references": sum(len(v)>1 for v in ref_parts.values()),
        }
    result["annotation_support"] = summarize_annotation_support(scoped_labels, seq_ids, locations, plan)
    return result, images, annotations, categories, plan


def audit_coco_camtrap(metadata, split_plan=None):
    return _inspect_coco_camtrap(metadata, split_plan)[0]
