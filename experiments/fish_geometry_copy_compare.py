"""Opt-in development-only comparison of digital-copy candidate methods.

No species predictions, no image publication, no independent biological labels.
Use an existing verified private registry and rights-hold manifest. Synthetic
copies are generated only in an owner-only temporary directory and never added
to the original bank or to any split.
"""
import argparse
from collections import Counter, defaultdict, deque
from itertools import combinations
import io
import json
from pathlib import Path
import sys
import tempfile
import time

from PIL import Image, ImageOps

from finder_audit import geometric_duplicates as g
from finder_audit import near_duplicates as n
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_rights_hold as rights

SCHEMA = "finder-fish-copy-development-v1"
MAX_ROWS = 128
COPY_N = 12
THRESHOLD = 6
TRANSFORMS = ("jpeg_resize", "crop_offcenter", "rotate90", "mirror",
              "crop_rotate_jpeg")
METHODS = ("hash_original", "hash_transform", "sift", "sift_with_mirror")


def linked_hold_ids(rows, held):
    """Propagate explicit holds across exact-byte, exact-locator and declared aliases."""
    by_key = defaultdict(set)
    links = {}
    for row in rows:
        token = row["record_id"]
        keys = [("sha", row["sha256"]), r.locator(row)]
        if row["duplicate_group"] is not None:
            keys.append(("declared_duplicate", row["duplicate_group"]))
        links[token] = keys
        for key in keys:
            by_key[key].add(token)
    reached, used, todo = set(held), set(), deque(held)
    while todo:
        for key in links[todo.popleft()]:
            if key not in used:
                used.add(key)
                new = by_key[key] - reached
                reached.update(new)
                todo.extend(new)
    return reached


def allowed_rows(rows, held):
    excluded = linked_hold_ids(rows, held)
    # A declared license must have passed the registry schema and rights-state
    # checks. Unknown or conflicting rights are never decoded in this study.
    allowed = [row for row in rows if row["record_id"] not in excluded
               and row["rights_state"] == "verified_declared"
               and row["license"] in r.LICENSES]
    return sorted(allowed, key=lambda row: (row["sha256"], row["record_id"])), len(excluded)


def jpeg_resize(im):
    out = im.copy()
    out.thumbnail((480, 480), Image.Resampling.LANCZOS)
    stream = io.BytesIO()
    out.save(stream, format="JPEG", quality=50)
    stream.seek(0)
    with Image.open(stream) as compressed:
        return compressed.copy()


def offcenter(im):
    w, height = im.size
    # 70% width/height, up-left offset; fixed irrespective of fish position.
    return im.crop((w//20, height//20, max(w//20+1, 3*w//4),
                    max(height//20+1, 3*height//4)))


def artificial_copy(im, name):
    if name == "jpeg_resize":
        return jpeg_resize(im)
    if name == "crop_offcenter":
        return offcenter(im)
    if name == "rotate90":
        return im.transpose(Image.Transpose.ROTATE_90)
    if name == "mirror":
        return ImageOps.mirror(im)
    if name == "crop_rotate_jpeg":
        return jpeg_resize(offcenter(im).transpose(Image.Transpose.ROTATE_90))
    raise ValueError("Unknown fixed transformation")


def hashes(im):
    return n.difference_hash(im), n.perceptual_hash(im)


def transform_hashes(im):
    w, height = im.size
    # Reuse prior fixed global-hash QC family: mirror, three right angles,
    # center 80% crop. Never choose transformations per pair or score.
    images = [im, ImageOps.mirror(im),
              *(im.transpose(t) for t in (Image.Transpose.ROTATE_90,
                                          Image.Transpose.ROTATE_180,
                                          Image.Transpose.ROTATE_270)),
              im.crop((w//10, height//10, max(w//10+1, 9*w//10),
                       max(height//10+1, 9*height//10)))]
    return [hashes(x) for x in images]


def near(a, b):
    return any((x ^ y).bit_count() <= THRESHOLD for x, y in zip(a, b))


def hash_candidates(a, b):
    plain = near(a[0], b[0])
    expanded = (plain or any(near(a[0], x) for x in b[1:])
                or any(near(x, b[0]) for x in a[1:]))
    return plain, expanded


def descriptors(im, work, cv2, detector):
    fingerprint = transform_hashes(im)
    # Fixed EXIF-oriented image from the existing strict decoder. SIFT already
    # resizes; use temporary PNG, never modify original pixels or metadata.
    paths = [work / "oriented.png", work / "mirror.png"]
    try:
        im.save(paths[0], format="PNG")
        ImageOps.mirror(im).save(paths[1], format="PNG")
        features = [g.features(p, cv2, detector) for p in paths]
    finally:
        for p in paths:
            p.unlink(missing_ok=True)
    return fingerprint, features


def compare(a, b, cv2, matcher):
    plain, expanded = hash_candidates(a[0], b[0])
    geometry = g.match_features(a[1][0], b[1][0], cv2, matcher)
    # Mirroring either member represents the same reflection relation. Try
    # both orientations to avoid a directional descriptor/matching asymmetry.
    mirrored = geometry is not None
    if not mirrored:
        mirrored = (g.match_features(a[1][0], b[1][1], cv2, matcher) is not None
                    or g.match_features(a[1][1], b[1][0], cv2, matcher) is not None)
    return dict(zip(METHODS, (plain, expanded, geometry is not None, mirrored)))


def _read(fd, row):
    raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
    if len(raw) != row["bytes"]:
        r.fail("Development byte count changed")
    v._pin(raw, row["sha256"], "development original")
    return raw


def run(root, registry, registry_pin, hold, hold_pin):
    """Return aggregate public-safe counts; private candidates separately."""
    cv2 = g._opencv()
    old_threads = cv2.getNumThreads()
    cv2.setNumThreads(1)
    try:
        with v._root_fd(root) as fd:
            rows = r.read_input(fd, registry, registry_pin, r.REGISTRY)["rows"]
            if len(rows) > MAX_ROWS:
                r.fail("Bounded experiment supports at most 128 registry records")
            raw = v._private_read(fd, hold, rights.MAX_JSON, "rights hold")
            v._pin(raw, hold_pin, "rights hold")
            held = rights.read_holds(raw, registry_pin, rows)
            permitted, held_count = allowed_rows(rows, held)
            detector = cv2.SIFT_create(nfeatures=g.KEYPOINT_LIMIT)
            matcher = cv2.BFMatcher(cv2.NORM_L2)
            usable = []
            excluded = 0
            start = time.monotonic()
            with tempfile.TemporaryDirectory(prefix="copy-development-", dir=root) as tmp:
                work = Path(tmp)
                for row in permitted:
                    raw = _read(fd, row)
                    try:
                        im = v._image(raw)
                    except h.NasoFieldError:
                        excluded += 1
                        continue
                    # Geometry has its own strict pixel cap.
                    if im.width * im.height > g.MAX_PIXELS:
                        excluded += 1
                        continue
                    usable.append((row, descriptors(im, work, cv2, detector)))
                extraction_s = time.monotonic()-start
                # No biological ground truth, no split changes: all distinct
                # asset entries are compared, not only image pairs with similar hashes.
                pair_totals = Counter()
                hits = []
                start = time.monotonic()
                for (a, da), (b, db) in combinations(usable, 2):
                    result = compare(da, db, cv2, matcher)
                    pair_totals.update(k for k, hit in result.items() if hit)
                    if any(result.values()):
                        hits.append({"left": a["record_id"], "right": b["record_id"],
                                     "methods": result})
                pair_s = time.monotonic()-start
                # SHA lexicographic order fixed before any descriptor results;
                # select first 12 successfully decoded distinct source digests.
                selected, seen = [], set()
                for row, desc in usable:
                    if row["sha256"] not in seen:
                        selected.append((row, desc))
                        seen.add(row["sha256"])
                    if len(selected) >= COPY_N:
                        break
                copies = {}
                start = time.monotonic()
                for name in TRANSFORMS:
                    totals = Counter()
                    for row, desc in selected:
                        im = v._image(_read(fd, row))
                        transformed = artificial_copy(im, name)
                        other = descriptors(transformed, work, cv2, detector)
                        result = compare(desc, other, cv2, matcher)
                        totals.update(k for k, hit in result.items() if hit)
                    copies[name] = {k: totals[k] for k in METHODS}
                copy_s = time.monotonic()-start
            count = len(usable)
            aggregate = {
                "schema": SCHEMA, "status": "development_digital_copy_candidates",
                "usage": r.USAGE, "registry_rows": len(rows),
                "explicit_holds": len(held), "held_and_linked_excluded": held_count,
                "other_rights_excluded": len(rows)-len(permitted)-held_count,
                "decode_or_size_excluded": excluded, "decoded": count,
                "original_pairs": count*(count-1)//2,
                "featureless_originals": sum(x[1][1][0].descriptors is None for x in usable),
                "candidate_pairs": {k: pair_totals[k] for k in METHODS},
                "union_candidate_pairs": len(hits),
                "synthetic_origins": len(selected), "synthetic_pairs_per_transform": len(selected),
                "synthetic_same_source_hits": copies,
                "hash_threshold": THRESHOLD, "geometry_algorithm": g.ALGORITHM,
                "opencv_version": cv2.__version__,
                "seconds": {"extraction": round(extraction_s,3), "original_pairs": round(pair_s,3),
                            "synthetic_pairs": round(copy_s,3)},
                "species_accuracy": None, "confidence": None, "training_performed": False,
                "model_eligible": False, "scientific_validation": False,
                "independence_certified": False,
            }
            return aggregate, hits
    finally:
        cv2.setNumThreads(old_threads)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    p.add_argument("--registry", required=True)
    p.add_argument("--registry-sha256", required=True)
    p.add_argument("--holds", required=True)
    p.add_argument("--holds-sha256", required=True)
    p.add_argument("--private-candidates", required=True,
                   help="New basename inside private root, never publish.")
    a = p.parse_args(argv)
    try:
        v._name(a.private_candidates)
        with v._root_fd(a.private_root) as fd:
            if v._exists_at(fd, a.private_candidates):
                r.fail("Candidate output already exists")
        aggregate, candidates = run(a.private_root, a.registry, a.registry_sha256,
                                    a.holds, a.holds_sha256)
        with v._root_fd(a.private_root) as fd:
            r.output_file(fd, a.private_candidates,
                          json.dumps(candidates, sort_keys=True, allow_nan=False).encode())
    except (h.NasoFieldError, ValueError, TypeError, OSError, RuntimeError):
        print("Copy study blocked: invalid private inputs or runtime.", file=sys.stderr)
        return 2
    print(json.dumps(aggregate, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
