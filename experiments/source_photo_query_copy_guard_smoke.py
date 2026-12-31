"""Exercise the query copy screen on three artificial edits of a pinned photo.

Development only. No species model, images published, or test of independence.
Choose the source by SHA order, never by scores. The temporary transformed
images exist only in memory and are not added to the registry.
"""
import argparse
import io
import json
from pathlib import Path
import time

from PIL import Image, ImageOps
from finder_audit import source_photo_query_copy_guard as guard
from finder_audit import source_photo_query as q
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights


def run(root, registry, registry_pin, boxes, boxes_pin, holds, holds_pin):
    with q.v._root_fd(root) as fd:
        obj, gallery, _, _ = s.reviewed_gallery(
            fd, registry, registry_pin, boxes, boxes_pin, [registry, boxes, holds])
        hold_raw = q.v._private_read(fd, holds, rights.MAX_JSON, "rights hold")
        q.v._pin(hold_raw, holds_pin, "rights hold")
        held = rights.read_holds(hold_raw, registry_pin, obj["rows"])
        rights.require_all_linked_gallery_held(obj["rows"], held, {row["record_id"] for row in gallery})
        if any(row["record_id"] in held for row in gallery):
            q.r.fail("Held reference in copy-screen gallery")
        if not gallery:
            q.r.fail("Gallery unavailable")
        source = min(gallery, key=lambda row: (row["sha256"], row["record_id"]))
        raw = q.v._private_read(fd, source["file"], q.h.MAX_IMAGE_BYTES, "source original")
        q.v._pin(raw, source["sha256"], "source original")
        im = q.v._image(raw)
        w, h = im.size
        resized = im.copy()
        resized.thumbnail((480, 480), Image.Resampling.LANCZOS)
        cases = {"jpeg_resize": (resized, "JPEG"),
                 "mirror": (ImageOps.mirror(im), "PNG"),
                 "offcenter_crop": (im.crop((w//20, h//20, 3*w//4, 3*h//4)), "PNG")}
        results = {}
        for label, (altered, fmt) in cases.items():
            buffer = io.BytesIO()
            altered.save(buffer, format=fmt, **({"quality": 50} if fmt == "JPEG" else {}))
            data = buffer.getvalue()
            pin = q.h._digest(data)
            if pin == source["sha256"]:
                q.r.fail("Expected digitally modified query")
            changed = q.v._image(data)
            filtered, origin = q.filter_gallery(obj["rows"], gallery, pin)
            selected, n_targets, _ = q.supported_gallery(filtered, obj["rows"])
            if origin != "unknown_not_certified" or n_targets < q.MIN_TARGET_LABELS:
                q.r.fail("Expected a supported, nonexact query")
            result = {"selected_references": len(selected), "origin": origin}
            for mode in ("hash", "hash_geometry"):
                start = time.perf_counter()
                screen = guard.screen(fd, changed, selected, mode)
                result[mode] = {"screen": screen, "seconds": round(time.perf_counter()-start, 3)}
            results[label] = result
    return {"usage": q.r.USAGE, "gallery_references": len(gallery),
            "source_selection": "first_gallery_original_by_sha", "source_groups": 1,
            "opencv_version": guard.g._opencv().__version__,
            "transformed_queries": len(results), "screen_results": results,
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "holds_sha256": holds_pin, "model_eligible": False,
            "training_performed": False, "scientific_validation": False,
            "independence_certified": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256"):
        p.add_argument("--"+name, required=True)
    a = p.parse_args()
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.holds, a.holds_sha256)
    except (q.h.NasoFieldError, ValueError, OSError, RuntimeError, ImportError):
        p.exit(2, "Copy-screen smoke blocked: private inputs, pins or local geometry.\n")
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
