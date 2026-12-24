"""Opt-in materialization of reviewed Camtrap DP image bindings.

Only explicitly supplied local bytes are read; the metadata filePath is
never used to locate an image. The original raster and its metadata are
copied unchanged, so the resulting dataset must remain private.
"""
from collections import Counter
import csv
from decimal import Decimal
import hashlib
from io import BytesIO, StringIO
from pathlib import Path, PurePosixPath, PureWindowsPath
from tempfile import TemporaryDirectory

from PIL import Image
from .camtrap_dp import _inspect_camtrap_dp, _candidate_support, _read, _digest, BOX
from .core import load_manifest
from .provenance import file_sha256, stable_digest

MAX_IMAGES = 10_000
MAX_IMAGE_BYTES = 64 * 1024 * 1024
MAX_TOTAL_BYTES = 2 * 1024**3
MAX_PIXELS = 40_000_000
FORMAT_INFO = {"JPEG": ("image/jpeg", ".jpg"), "PNG": ("image/png", ".png")}
FIELDS = ("image", "label", "split", "group", "sequence", "x0", "y0", "x1", "y1")


def _bindings(raw):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if set(reader.fieldnames or []) != {"mediaID", "image"} or len(reader.fieldnames or []) != 2:
        raise ValueError("Image map requires exactly mediaID,image columns")
    result = {}
    for row in reader:
        if len(result) >= MAX_IMAGES:
            raise ValueError("Image map exceeds 10,000 selections")
        if None in row or any(not isinstance(v, str) or not v.strip() for v in row.values()):
            raise ValueError("Image map contains malformed or empty values")
        key, path = row["mediaID"].strip(), row["image"].strip()
        if key in result:
            raise ValueError("Image map contains duplicate mediaID")
        result[key] = path
    if not result:
        raise ValueError("Image map is empty")
    return result


def _local_image(root, value):
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    if ("\\" in value or ":" in value or posix.is_absolute() or windows.is_absolute()
            or windows.drive or ".." in posix.parts):
        raise ValueError("Image map requires local relative paths inside image root")
    path = (root / value).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Selected image must be an existing local file inside image root")
    return path


def _pixel_box(observation, width, height):
    # Decimal avoids binary floating-point rounding at integral pixel edges.
    # Bound decimal precision before exact rational arithmetic so tiny
    # positive boxes stay positive without unbounded integer allocation.
    from fractions import Fraction
    decimals = [Decimal(observation[k]) for k in BOX]
    if any(len(v.as_tuple().digits)>64 or abs(v.as_tuple().exponent)>128 for v in decimals):
        raise ValueError("Selected box exceeds supported decimal precision")
    x, y, w, h = map(Fraction, decimals)
    if min(x, y) < 0 or min(w, h) <= 0 or x+w > 1 or y+h > 1:
        raise ValueError("Selected box exceeds exact normalized bounds")
    import math
    box = (math.floor(x*width), math.floor(y*height),
           math.ceil((x+w)*width), math.ceil((y+h)*height))
    if not (0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height):
        raise ValueError("Selected box cannot be represented in image pixels")
    return box


def _image_details(raw, declared_type):
    with Image.open(BytesIO(raw)) as im:
        info = FORMAT_INFO.get(im.format)
        if info is None or (declared_type is not None and info[0] != declared_type):
            raise ValueError("Selected image must be JPEG/PNG matching its declared media type")
        if im.width * im.height > MAX_PIXELS:
            raise ValueError("Selected image exceeds 40 million pixels")
        # PNG getexif() may load the image and invalidate verify(); verify first.
        im.verify()
    # verify alone does not necessarily decode all pixel data.
    with Image.open(BytesIO(raw)) as im:
        if getattr(im, "n_frames", 1) != 1 or im.getexif().get(274, 1) != 1:
            raise ValueError("Selected image must have one frame and no EXIF orientation transform")
        im.load()
        return im.width, im.height, info[1]


def import_camtrap_dp(package, splits, image_map, image_root, output, *, expected_descriptor=None):
    """Build a dataset subdirectory only after every selected row validates."""
    report, deployments, media, candidates, plan = _inspect_camtrap_dp(package, splits)
    if plan is None:
        raise ValueError("An explicit deployment split plan is required")
    if expected_descriptor is not None and report["source_sha256"]["datapackage"] != expected_descriptor:
        raise ValueError("Package descriptor changed during import")
    raw_map = _read(image_map)
    bindings = _bindings(raw_map)
    root, output = Path(image_root).resolve(), Path(output)
    if not root.is_dir() or (output/"dataset").exists():
        raise ValueError("Image root must exist and dataset output must be fresh")

    # Validate all metadata and path bindings before accessing any image bytes.
    selected = []
    paths = set()
    for key, value in sorted(bindings.items()):
        if key not in candidates:
            raise ValueError("Selected media is unknown or fails conservative candidate rules")
        m, o = media[key], candidates[key]
        d = deployments[m["deploymentID"]]
        if not d["locationID"]:
            raise ValueError("Selected media lacks locationID; no camera group is inferred")
        path = _local_image(root, value)
        if path in paths:
            raise ValueError("A local image path is bound more than once")
        paths.add(path)
        selected.append((path, m, o, d["locationID"], plan[m["deploymentID"]]["split"]))
    if not any(row[-1] == "test" for row in selected):
        raise ValueError("At least one selected test image is required")
    locations = {k: f"location-{i:05d}" for i,k in enumerate(sorted({r[3] for r in selected}),1)}
    events = {k: f"event-{i:05d}" for i,k in enumerate(sorted({r[2]["eventID"] for r in selected}),1)}
    total, counts, images = 0, Counter(), []
    # TemporaryDirectory lives on the destination filesystem; an invalid
    # selection leaves no usable partial dataset, even if earlier files passed.
    with TemporaryDirectory(prefix=".camtrap-stage-", dir=output) as staging:
        staging = Path(staging)
        (staging/"images").mkdir()
        manifest = staging/"manifest.csv"
        with manifest.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for i, (path,m,o,location,split) in enumerate(selected,1):
                with path.open("rb") as src:
                    raw = src.read(MAX_IMAGE_BYTES+1)
                if len(raw)>MAX_IMAGE_BYTES or total+len(raw)>MAX_TOTAL_BYTES:
                    raise ValueError("Selected images exceed per-file or total byte limit")
                width,height,suffix = _image_details(raw, m["fileMediatype"])
                box = _pixel_box(o,width,height)
                relative = f"images/image-{i:05d}{suffix}"
                (staging/relative).write_bytes(raw)
                writer.writerow(dict(zip(FIELDS,(relative,o["scientificName"],split,
                    locations[location],events[o["eventID"]],*box))))
                images.append(hashlib.sha256(raw).hexdigest())
                total += len(raw)
                counts[split] += 1
        load_manifest(manifest)
        result = {"schema_version":1,"scope":"explicit_local_public_candidate_import",
                  "source_sha256":{**report["source_sha256"],"image_map":_digest(raw_map)},
                  "profile_family":report["profile_family"],"profile_version":report["profile_version"],
                  "selected_images":len(selected),"selected_bytes":total,
                  "selected_splits":{s:counts[s] for s in ("train","validation","test")},
                  "selected_location_groups":len(locations),"selected_events":len(events),
                  "selected_support":_candidate_support({key:candidates[key] for key in bindings},deployments,media,plan),
                  "selected_repeated_byte_hashes":sum(v>1 for v in Counter(images).values()),
                  "package_split_preflight":report["split_plan"],
                  "manifest_sha256":file_sha256(manifest),
                  "ordered_image_sha256_digest":stable_digest(images),
                  "limitations":["User-provided local bindings and labels are not independently authenticated.",
                      "No media URLs fetched. Public flags are not permission or proof of privacy.",
                      "Original image bytes, including embedded metadata, are retained; keep dataset private.",
                      "No duplicate removal, inference, training-history or independent-split guarantee. Run scan next."]}
        staging.rename(output/"dataset")
    return result
