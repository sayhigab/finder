"""Bounded, local TIFF channel audit. No image conversion or label inference."""
from collections import Counter, defaultdict
import hashlib
import os
from io import BytesIO
from pathlib import Path, PurePosixPath, PureWindowsPath
import struct

import numpy as np
from PIL import Image

from .microscopy_sites import _rows, SPLITS
from .provenance import stable_digest

FIELDS = ("acquisition_id", "plate_id", "well_id", "site_id", "channel_id", "split", "image")
MAX_FILES = 4096
MAX_FILE_BYTES = 64 * 1024**2
MAX_TOTAL_BYTES = 2 * 1024**3
MAX_PIXELS = 40_000_000
MAX_TOTAL_PIXELS = 500_000_000


def _local_file(root, value):
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    if (posix.is_absolute() or windows.is_absolute() or windows.drive or ":" in value
            or "\\" in value or any(part in ("", ".", "..") for part in value.split("/"))):
        raise ValueError("TIFF manifest requires portable relative paths")
    path = root
    for part in posix.parts:
        path /= part
        if path.is_symlink():
            raise ValueError("Symlinked TIFF paths are not allowed")
    if not path.is_file() or not path.resolve().is_relative_to(root):
        raise ValueError("TIFF is not a regular local file inside the root")
    return path


def _single(value):
    # Pillow exposes scalar TIFF tags and one-element tuples.
    if isinstance(value, tuple):
        return value[0] if len(value) == 1 else None
    return value


def decode_tiff(raw, pixel_budget=None):
    """Return a native unsigned 2D channel without reducing its bit depth."""
    # Explicit format restricts decoding to TIFF. No implicit RGB/8-bit conversion.
    with Image.open(BytesIO(raw), formats=("TIFF",)) as im:
        if im.n_frames != 1:
            raise ValueError("Only single-page TIFF channels are supported")
        width, height = im.size
        if min(width, height) < 1 or width * height > min(MAX_PIXELS, pixel_budget if pixel_budget is not None else MAX_PIXELS):
            raise ValueError("TIFF channel exceeds pixel budget")
        tags = im.tag_v2
        bits = _single(tags.get(258))
        if (bits not in (8, 16) or _single(tags.get(262)) != 1
                or _single(tags.get(277, 1)) != 1 or _single(tags.get(339, 1)) != 1
                or _single(tags.get(274, 1)) != 1 or tags.get(338)):
            raise ValueError("TIFF requires unsigned 8/16-bit MINISBLACK grayscale, no extras or orientation transform")
        im.load()
        pixels = np.asarray(im)
        if (pixels.shape != (height, width) or pixels.dtype.kind != "u"
                or pixels.dtype.itemsize * 8 != bits):
            raise ValueError("Decoded TIFF does not preserve declared grayscale bit depth and shape")
        return pixels.astype("u1" if bits == 8 else "=u2", copy=False)


def pixel_digest(pixels):
    height, width = pixels.shape
    bits = pixels.dtype.itemsize * 8
    canonical = np.ascontiguousarray(pixels, dtype="u1" if bits == 8 else "<u2")
    h = hashlib.sha256(struct.pack(">QQB", width, height, bits))
    h.update(memoryview(canonical).cast("B"))
    return h.hexdigest()


def inspect_tiff(raw, pixel_budget=None):
    """Return exact grayscale shape, bit depth, and canonical decoded digest."""
    pixels = decode_tiff(raw, pixel_budget)
    height, width = pixels.shape
    return width, height, pixels.dtype.itemsize * 8, pixel_digest(pixels)


def validated_bindings(manifest, image_root):
    """Validate all declared slots and local paths before decoding any pixel."""
    manifest_hash, rows = _rows(manifest, FIELDS)
    root = Path(image_root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Image root must be a trusted local directory")
    root = root.resolve()
    bindings = []
    slots, paths = set(), set()
    well_splits = {}
    for acquisition, plate, well, site, channel, split, image in rows:
        if len(bindings) >= MAX_FILES:
            raise ValueError("TIFF manifest exceeds 4096 files")
        key = (acquisition, plate, well, site)
        if split not in SPLITS or well_splits.setdefault((plate, well), split) != split:
            raise ValueError("Each physical plate/well requires a consistent declared split")
        if (key, channel) in slots:
            raise ValueError("Duplicate declared site/channel slot")
        slots.add((key, channel))
        path = _local_file(root, image)
        if path in paths:
            raise ValueError("Repeated local TIFF file path")
        paths.add(path)
        bindings.append((key, channel, split, path))
    if not bindings:
        raise ValueError("TIFF manifest is empty")

    return manifest_hash, bindings, well_splits


def read_tiff_bytes(path, remaining_bytes, seen_inodes):
    with path.open("rb") as f:
        stat = os.fstat(f.fileno())
        inode = (stat.st_dev, stat.st_ino)
        if stat.st_ino and inode in seen_inodes:
            raise ValueError("Repeated physical TIFF file")
        if stat.st_ino:
            seen_inodes.add(inode)
        raw = f.read(min(MAX_FILE_BYTES,remaining_bytes)+1)
    if not raw or len(raw)>MAX_FILE_BYTES or len(raw)>remaining_bytes:
        raise ValueError("TIFF file or aggregate byte budget exceeded")
    return raw


def audit_microscopy_tiffs(manifest, channels, image_root):
    channel_hash, channel_rows = _rows(channels, ("channel_id",))
    expected = set()
    for (channel,) in channel_rows:
        if channel in expected or len(expected) >= 64:
            raise ValueError("Duplicate or more than 64 expected channels")
        expected.add(channel)
    if not expected:
        raise ValueError("No expected channels")
    manifest_hash, bindings, well_splits = validated_bindings(manifest, image_root)

    sites = defaultdict(dict)
    byte_groups, pixel_groups = defaultdict(Counter), defaultdict(Counter)
    depth = Counter()
    shapes_seen = Counter()
    per_split = defaultdict(Counter)
    total = 0
    decoded_pixels = 0
    digest_records = []
    seen_inodes = set()
    for key, channel, split, path in bindings:
        raw = read_tiff_bytes(path, MAX_TOTAL_BYTES-total, seen_inodes)
        total += len(raw)
        byte_hash = hashlib.sha256(raw).hexdigest()
        width,height,bits,pixel_hash = inspect_tiff(raw, MAX_TOTAL_PIXELS-decoded_pixels)
        decoded_pixels += width*height
        digest_records.append([byte_hash,pixel_hash])
        sites[key][channel] = (width,height,bits)
        byte_groups[byte_hash][split] += 1
        pixel_groups[pixel_hash][split] += 1
        depth[bits] += 1
        shapes_seen[width,height,bits] += 1
        per_split[split]["decoded_tiffs"] += 1
    for key, members in sites.items():
        split = well_splits[key[1:3]]
        s = per_split[split]
        s["observed_sites"] += 1
        missing = expected-members.keys()
        unexpected = members.keys()-expected
        shapes = {spec[:2] for spec in members.values()}
        depths = {spec[2] for spec in members.values()}
        s["missing_expected_channel_slots"] += len(missing)
        s["unexpected_channel_rows"] += len(unexpected)
        s["sites_with_shape_mismatch"] += len(shapes)>1
        s["sites_with_mixed_bit_depth"] += len(depths)>1
        s["complete_geometry_sites"] += not (missing or unexpected or len(shapes)>1 or len(depths)>1)
    fields=("decoded_tiffs","observed_sites","missing_expected_channel_slots","unexpected_channel_rows",
            "sites_with_shape_mismatch","sites_with_mixed_bit_depth","complete_geometry_sites")
    summary = {split:{"well_records":sum(v==split for v in well_splits.values()),
                     **{k:per_split[split][k] for k in fields}} for split in SPLITS}
    counts={k:sum(s[k] for s in summary.values()) for k in summary["train"]}
    for prefix,groups in (("byte",byte_groups),("pixel",pixel_groups)):
        repeats=[g for g in groups.values() if sum(g.values())>1]
        counts[f"repeated_{prefix}_groups"]=len(repeats)
        counts[f"cross_split_{prefix}_groups"]=sum(len(g)>1 for g in repeats)
    return {"schema_version":1,"dataset_format":"Microscopy TIFFs","scope":"selected_local_tiff_channels",
            "source_sha256":{"metadata":manifest_hash,"channels":channel_hash,
                             "ordered_file_and_pixel_digests":stable_digest(digest_records)},
            "counts":{**counts,"expected_channel_count":len(expected),"total_file_bytes":total,
                      "decoded_pixels":decoded_pixels,"eight_bit_tiffs":depth[8],"sixteen_bit_tiffs":depth[16]},
            "shape_histogram":[{"width":w,"height":h,"bit_depth":b,"decoded_tiffs":n}
                               for (w,h,b),n in sorted(shapes_seen.items())],
            "split_plan":{"assignment_scope":"selected_wells","split_summary":summary},
            "limitations":["Only explicitly selected local unsigned single-page grayscale TIFF channels are decoded.",
                           "Equal shapes and bit depths do not establish optical alignment or scientific validity.",
                           "Pixel equality compares exact decoded values, including shape and bit depth, not biological identity.",
                           "No raw filenames, pixels, metadata strings, model outputs or per-file digests are exported."]}
