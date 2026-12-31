"""Audit the effect of embedded RGB ICC profiles on development photos.

No output images, labels, profile descriptions, per-asset results, fitting or
classification. Never infer an untagged photo's source color space. This
diagnostic does not change the frozen model preprocessing rule.
"""
import argparse
from collections import Counter
import io
import json
from pathlib import Path
import sys
import warnings

import numpy as np
from PIL import Image, ImageCms, __version__ as PIL_VERSION

from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_components as c
from finder_audit import source_photo_palette as palette
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

RULE = "strict_rgb_embedded_icc_to_srgb_relative_colorimetric_flags0_audit_v1"
MAX_ICC_BYTES = 1024 * 1024
TILE_ROWS = 128
STATES = ("candidate", "contextual_candidate", "dev_visual_reviewed",
          "contextual_visual_reviewed")


def decode_views(raw):
    # Use the same exact decoder as the existing, frozen encoder pipeline.
    # Do not silently transform a CMYK, transparent, or invalid original.
    try:
        base = v._image(raw)
    except h.NasoFieldError:
        return "strict_decode_failed", None, None
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            with Image.open(io.BytesIO(raw)) as original:
                has_profile = "icc_profile" in original.info
                icc = original.info.get("icc_profile")
            if not has_profile:
                return "untagged", base, None
            if not isinstance(icc, bytes) or not 0 < len(icc) <= MAX_ICC_BYTES:
                return "invalid_or_unsupported_icc", base, None
            profile = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            if profile.profile.xcolor_space.strip() != "RGB":
                return "invalid_or_unsupported_icc", base, None
            result = ImageCms.profileToProfile(
                base, profile, ImageCms.createProfile("sRGB"),
                renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
                outputMode="RGB", flags=0)
            if result.mode != "RGB" or result.size != base.size:
                r.fail("Unexpected managed color geometry")
            return "managed", base, result
    except (ImageCms.PyCMSError, OSError, ValueError, TypeError, Warning):
        return "invalid_or_unsupported_icc", base, None


def pixel_difference(a, b):
    if (a.mode != "RGB" or b.mode != "RGB" or a.size != b.size
            or not 0 < a.width*a.height <= h.MAX_IMAGE_PIXELS):
        r.fail("Two same-size bounded opaque RGB views required")
    total = 0
    largest = 0
    changed_pixels = 0
    for top in range(0, a.height, TILE_ROWS):
        rect = (0, top, a.width, min(a.height, top + TILE_ROWS))
        aa = np.asarray(a.crop(rect), dtype=np.int16)
        bb = np.asarray(b.crop(rect), dtype=np.int16)
        delta = np.abs(aa - bb)
        total += int(delta.sum(dtype=np.int64))
        largest = max(largest, int(delta.max()))
        changed_pixels += int(np.count_nonzero(np.any(delta != 0, axis=2)))
    return total / (3*a.width*a.height), largest, changed_pixels / (a.width*a.height)


def measures(a, b):
    mean, largest, changed = pixel_difference(a, b)
    x, y = palette.histograms(a), palette.histograms(b)
    return {"mean_channel_abs_delta": mean, "max_channel_abs_delta": largest,
            "changed_pixel_fraction": changed,
            "hsv_affinity": palette.affinity(x["hsv"], y["hsv"]),
            "chroma_affinity": palette.affinity(x["rgb_chromaticity"], y["rgb_chromaticity"])}


def summarize(states, values):
    return {"assets": sum(states.values()), "states": dict(sorted(states.items())),
            "managed_assets": len(values),
            "changed_managed_assets": sum(x["max_channel_abs_delta"] > 0 for x in values),
            "mean_delta_over_5_assets": sum(x["mean_channel_abs_delta"] > 5 for x in values),
            "max_delta_over_20_assets": sum(x["max_channel_abs_delta"] > 20 for x in values),
            "largest_mean_channel_abs_delta": max((x["mean_channel_abs_delta"] for x in values), default=None),
            "largest_channel_abs_delta": max((x["max_channel_abs_delta"] for x in values), default=None),
            "largest_changed_pixel_fraction": max((x["changed_pixel_fraction"] for x in values), default=None),
            "smallest_hsv_affinity": min((x["hsv_affinity"] for x in values), default=None),
            "smallest_chroma_affinity": min((x["chroma_affinity"] for x in values), default=None)}


def run(root, registry, registry_pin, boxes_file, boxes_pin, holds_file, holds_pin, usage):
    if usage != r.USAGE or len({registry, boxes_file, holds_file}) != 3:
        r.fail("Explicit usage and distinct private manifests required")
    with v._root_fd(root) as fd:
        obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
        rows, audit = obj["rows"], obj["audit"]
        if not isinstance(audit, dict) or set(audit) != {x["record_id"] for x in rows}:
            r.fail("Invalid stored audit coverage")
        raw = v._private_read(fd, holds_file, rights.MAX_JSON, "rights hold")
        v._pin(raw, holds_pin, "rights hold")
        held = rights.read_holds(raw, registry_pin, rows)
        # Exclude all aliases in the declared digital component before any
        # pixels are opened. Shared author/event is not a rights equivalence.
        digital = c.components(rows, "digital")
        hold_components = {digital[token] for token in held}
        excluded = {token for token, component in digital.items() if component in hold_components}
        active = {}
        for row in rows:
            token = row["record_id"]
            if token in excluded:
                continue
            entry = audit[token]
            if (not isinstance(entry, dict) or entry.get("state") not in STATES
                    or entry.get("representative") != token):
                continue
            if (row["rights_state"] != "verified_declared" or row["photo_credit"] is None
                    or row["license"] not in r.LICENSES or r.LICENSES[row["license"]] != row["license_url"]
                    or row["rights_evidence_url"] is None):
                r.fail("Stored active asset lacks required declared rights")
            active[token] = row
        if set((registry, boxes_file, holds_file)) & {row["file"] for row in rows}:
            r.fail("Ancillary inputs cannot be original photo files")
        raw = v._private_read(fd, boxes_file, r.MAX_JSON, "box manifest")
        v._pin(raw, boxes_pin, "box manifest")
        eligible = {token: row for token, row in active.items()
                    if audit[token]["state"] in s.STATES and row["modality"] in s.MODALITIES
                    and row["taxon"]["rank"] == "species" and row["taxon"]["name"] in s.LABELS}
        boxes = s.boxes_manifest(raw, registry_pin, eligible)
        rights.require_all_linked_gallery_held(rows, held, set(boxes))
        scopes = ("active_bank_whole", "reviewed_gallery_whole", "reviewed_gallery_focal")
        states = {scope: Counter() for scope in scopes}
        values = {scope: [] for scope in scopes}
        for token, row in sorted(active.items()):
            raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "source original")
            if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
                r.fail("Original bytes do not match pinned registry")
            state, base, managed = decode_views(raw)
            states[scopes[0]][state] += 1
            if token in boxes:
                if base is None:
                    r.fail("Reviewed gallery original failed strict decode")
                focal = s.crop_image(base, boxes[token])
                states[scopes[1]][state] += 1
                states[scopes[2]][state] += 1
            if managed is None:
                continue
            whole = measures(base, managed)
            values[scopes[0]].append(whole)
            if token in boxes:
                values[scopes[1]].append(whole)
                values[scopes[2]].append(measures(focal, s.crop_image(managed, boxes[token])))
    return {"schema": "finder-source-photo-color-profile-audit-v1",
            "rule": RULE, "usage": r.USAGE, "registry_sha256": registry_pin,
            "boxes_sha256": boxes_pin, "holds_sha256": holds_pin,
            "registry_records": len(rows), "explicit_holds": len(held),
            "held_digital_component_records_excluded": len(excluded),
            "other_nonactive_records_excluded": len(rows)-len(excluded)-len(active),
            "pillow_version": PIL_VERSION, "littlecms_version": ImageCms.core.littlecms_version,
            "scopes": {scope: summarize(states[scope], values[scope]) for scope in scopes},
            "originals_modified": False, "biological_colour_confirmation": False,
            "ambient_light_corrected": False, "untagged_profile_assumed": False,
            "frozen_preprocessing_changed": False, "model_eligible": False,
            "training_performed": False, "scientific_validation": False,
            "independence_certified": False}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    a = p.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.holds, a.holds_sha256, a.usage)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError,
            RuntimeError, KeyError, Warning, SyntaxError, MemoryError):
        print("Color profile audit blocked: invalid private inputs or image geometry.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
