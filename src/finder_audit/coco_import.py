"""Conservative local CCT import. No source media references are dereferenced."""
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import hashlib
from io import BytesIO, StringIO
import math
from pathlib import Path, PurePosixPath, PureWindowsPath
from tempfile import TemporaryDirectory

from PIL import Image

from .camtrap_import import (FIELDS, MAX_IMAGES, MAX_IMAGE_BYTES, MAX_TOTAL_BYTES, MAX_PIXELS,
                             _image_details, _local_image)
from .coco_camtrap import (_inspect_coco_camtrap, _read, _box_state, _dimension_state, SPLITS)
from .core import load_manifest
from .provenance import file_sha256, stable_digest


def _review_map(raw, images):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != ["image_id", "image", "category_id"]:
        raise ValueError("Review map requires image_id,image,category_id columns")
    lookup = {str(k): k for k in images}
    if len(lookup) != len(images):
        raise ValueError("Ambiguous CCT image identifiers")
    bindings = {}
    for row in reader:
        if len(bindings) >= MAX_IMAGES:
            raise ValueError("Review map exceeds 10,000 selections")
        if None in row or any(not isinstance(v, str) or not v.strip() or v.strip()!=v for v in row.values()):
            raise ValueError("Malformed review map row")
        key = lookup.get(row["image_id"])
        if key is None or key in bindings:
            raise ValueError("Unknown or repeated review map image")
        bindings[key] = (row["image"], row["category_id"])
    if not bindings:
        raise ValueError("Review map is empty")
    return bindings


def _checked_path(root, value):
    # Check each component before resolving; never follow a mapped symlink.
    parts = PurePosixPath(value).parts
    if any((root.joinpath(*parts[:i])).is_symlink() for i in range(1, len(parts)+1)):
        raise ValueError("Mapped CCT paths must not contain symlinks")
    return _local_image(root, value)


def _box_pixels(annotation, width, height):
    state = _box_state(annotation, {"width": width, "height": height}, "declared")
    if state not in ("valid_absolute", "valid_relative"):
        raise ValueError("Selected CCT box is not within declared bounds")
    relative = state == "valid_relative"
    x,y,w,h = (Fraction(str(v)) for v in annotation["bbox_relative" if relative else "bbox"])
    sx,sy = (width,height) if relative else (1,1)
    return math.floor(x*sx), math.floor(y*sy), math.ceil((x+w)*sx), math.ceil((y+h)*sy)


def _aliases(keys, name):
    # Mixed typed identities remain distinct; sort by explicit type.
    return {k: f"{name}-{i:05d}" for i,k in enumerate(sorted(set(keys), key=lambda v:(type(v).__name__,v)),1)}


def _cct_image_details(raw, declared_size, allow_mpo):
    """Accept only a declared primary plus a tagged, smaller JPEG thumbnail."""
    with Image.open(BytesIO(raw)) as im:
        fmt = im.format
        if fmt != "MPO":
            # Pillow can fall back to JPEG on malformed MPF data.
            if fmt == "JPEG" and any(marker == "APP2" and data.startswith(b"MPF\0")
                                     for marker, data in im.applist):
                # SWG also contains legitimate single-image MP indexes.
                # Pillow's MP parser is used by its own MPO format detection.
                try:
                    index = im._getmp()
                    entries = index[0xB002]
                    valid = (index[0xB001] == 1 and len(entries) == 1
                             and entries[0]["DataOffset"] == 0
                             and entries[0]["Attribute"]["MPType"] == "Baseline MP Primary Image")
                except (AttributeError, KeyError, TypeError, ValueError, SyntaxError, IndexError):
                    valid = False
                if not valid:
                    raise ValueError("Invalid or ambiguous multi-picture JPEG metadata")
            width, height, suffix = _image_details(raw, None)
            return width, height, suffix, fmt
        if allow_mpo is not True:
            raise ValueError("Selected image must be JPEG/PNG; MPO requires explicit primary-frame opt-in")
        if im.n_frames != 2 or im.tell() != 0:
            raise ValueError("MPO must have exactly two frames")
        entries = im.mpinfo.get(0xB002, [])
        if (len(entries) != 2
                or entries[0]["Attribute"]["MPType"] != "Baseline MP Primary Image"
                or entries[1]["Attribute"]["MPType"] not in {
                    "Large Thumbnail (VGA Equivalent)", "Large Thumbnail (Full HD Equivalent)"}):
            raise ValueError("MPO needs an explicitly tagged primary and thumbnail")
        if im.size != declared_size or im.width * im.height > MAX_PIXELS:
            raise ValueError("MPO primary dimensions differ from declaration or exceed pixel limit")
        if im.getexif().get(274, 1) != 1:
            raise ValueError("MPO primary must have no EXIF orientation transform")
        im.load()
        primary = im.size
        im.seek(1)
        if (not all(0 < a < b for a, b in zip(im.size, primary))
                or im.width * im.height > MAX_PIXELS
                or im.getexif().get(274, 1) != 1):
            raise ValueError("MPO thumbnail must be smaller on both axes and unrotated")
        im.load()
    # Reopen the unchanged byte stream, just as downstream Finder readers do.
    with Image.open(BytesIO(raw)) as primary_image:
        if primary_image.format != "MPO" or primary_image.tell() != 0 or primary_image.size != declared_size:
            raise ValueError("MPO primary is not stable on reopen")
        primary_image.load()
    return *declared_size, ".jpg", "MPO"


def import_coco_camtrap(metadata, splits, image_map, image_root, output, *,
                        reviewed=False, expected_metadata=None, allow_verified_primary_mpo=False):
    if reviewed is not True:
        raise ValueError("Explicit review and local image use permission must be confirmed")
    report, images, annotations, categories, plan = _inspect_coco_camtrap(metadata, splits)
    if plan is None:
        raise ValueError("Explicit full CCT split plan required")
    if expected_metadata is not None and report["source_sha256"]["metadata"] != expected_metadata:
        raise ValueError("CCT metadata changed during import")
    raw_map = _read(image_map)
    bindings = _review_map(raw_map, images)
    root, output = Path(image_root).resolve(), Path(output)
    if not root.is_dir() or (output/"dataset").exists() or (output/"dataset").is_symlink():
        raise ValueError("Image root must exist and dataset output must be fresh")
    by_image = defaultdict(list)
    sequence_locations = defaultdict(set)
    for image in images.values():
        if image.get("seq_id") not in (None,""):
            location = image.get("location")
            sequence_locations[image["seq_id"]].add(None if location in (None,"") else location)
    for annotation in annotations.values():
        if annotation["image_id"] in bindings:
            by_image[annotation["image_id"]].append(annotation)
    references = Counter(i["file_name"] for i in images.values())
    selected, paths, label_ids = [], set(), {}
    # First validate all declarations; no image bytes opened in this loop.
    for key,(value,reviewed_category) in sorted(bindings.items(),key=lambda r:str(r[0])):
        im, rows = images[key], by_image[key]
        loc, seq = im.get("location"), im.get("seq_id")
        if (loc in (None,"") or seq in (None,"") or sequence_locations[seq] != {loc}
                or (im.get("corrupt") is not None and im.get("corrupt") is not False)
                or references[im["file_name"]] != 1):
            raise ValueError("Selected CCT image has missing or ambiguous location/sequence/reference or corrupt flag")
        if len(rows)!=1 or rows[0].get("sequence_level_annotation") is not False:
            raise ValueError("Selected CCT image needs exactly one explicit image-level annotation")
        a = rows[0]
        cat = a["category_id"]
        name = categories[cat]["name"]
        if (str(cat)!=reviewed_category or cat==0 or name.strip()!=name
                or name.casefold() in {"empty","human","person","vehicle","unknown","blank","false trigger"}):
            raise ValueError("Selected CCT category is unconfirmed or not an eligible reviewed animal label")
        if name in label_ids and label_ids[name]!=cat:
            raise ValueError("Selected CCT category names are ambiguous")
        label_ids[name]=cat
        if _box_state(a,im,_dimension_state(im)) not in ("valid_absolute","valid_relative"):
            raise ValueError("Selected CCT box needs valid geometry and declared dimensions")
        # Reject absolute/remote paths before touching the filesystem.
        posix, windows = PurePosixPath(value), PureWindowsPath(value)
        if (posix.is_absolute() or windows.is_absolute() or windows.drive or
                ":" in value or "\\" in value or ".." in posix.parts):
            raise ValueError("Mapped CCT image must be a local relative path")
        path = _checked_path(root,value)
        if path in paths:
            raise ValueError("A mapped local image path is repeated")
        paths.add(path)
        selected.append((path,im,a,name,loc,seq,plan[key]))
    if not any(r[-1]=="test" for r in selected):
        raise ValueError("At least one selected test image required")
    groups = _aliases((r[4] for r in selected),"location")
    sequences = _aliases((r[5] for r in selected),"sequence")
    group_parts, sequence_parts = defaultdict(set), defaultdict(set)
    counts, formats, hashes, total = Counter(), Counter(), [], 0
    with TemporaryDirectory(prefix=".cct-stage-",dir=output) as stage:
        stage = Path(stage)
        (stage/"images").mkdir()
        manifest = stage/"manifest.csv"
        with manifest.open("w",newline="",encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(FIELDS)
            for i,(path,im,a,name,loc,seq,split) in enumerate(selected,1):
                with path.open("rb") as handle:
                    raw=handle.read(MAX_IMAGE_BYTES+1)
                if len(raw)>MAX_IMAGE_BYTES or total+len(raw)>MAX_TOTAL_BYTES:
                    raise ValueError("Selected images exceed per-file or total byte limit")
                width,height,suffix,fmt=_cct_image_details(raw,(im["width"],im["height"]),allow_verified_primary_mpo)
                formats[fmt]+=1
                if (width,height)!=(im["width"],im["height"]):
                    raise ValueError("Actual image dimensions differ from CCT declaration")
                relative=f"images/image-{i:05d}{suffix}"
                (stage/relative).write_bytes(raw)
                writer.writerow((relative,name,split,groups[loc],sequences[seq],*_box_pixels(a,width,height)))
                hashes.append(hashlib.sha256(raw).hexdigest())
                total+=len(raw)
                counts[split]+=1
                group_parts[loc].add(split)
                sequence_parts[seq].add(split)
        load_manifest(manifest)
        result={"schema_version":1,"scope":"explicit_reviewed_local_cct_import",
                "source_sha256":{**report["source_sha256"],"image_map":hashlib.sha256(raw_map).hexdigest()},
                "selected_images":len(selected),"selected_bytes":total,
                "allow_verified_primary_mpo":bool(allow_verified_primary_mpo),
                "selected_source_formats":{f:formats[f] for f in ("JPEG","PNG","MPO")},
                "selected_splits":{s:counts[s] for s in SPLITS},
                "selected_location_groups":len(groups),"selected_sequences":len(sequences),
                "selected_cross_split_locations":sum(len(p)>1 for p in group_parts.values()),
                "selected_cross_split_sequences":sum(len(p)>1 for p in sequence_parts.values()),
                "selected_repeated_byte_hashes":sum(v>1 for v in Counter(hashes).values()),
                "source_split_preflight":report["split_plan"],
                "manifest_sha256":file_sha256(manifest),
                "ordered_image_sha256_digest":stable_digest(hashes),
                "limitations":["Review map asserts permission and reviewed animal labels; these are not independently authenticated.",
                               "No source file references or media URLs fetched. No inferred labels, locations or sequence IDs.",
                               "Original bytes including embedded metadata and auxiliary frames retained; keep dataset private.",
                               "MPO opt-in checks decoder, frame tags, dimensions and orientation, not annotation correctness or matching thumbnail content. Only primary pixels enter downstream analysis.",
                               "No duplicate removal or independence guarantee. Run scan next."]}
        stage.rename(output/"dataset")
    return result
