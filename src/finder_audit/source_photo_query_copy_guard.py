"""Bounded, optional query-to-gallery digital-copy screen.

A candidate is not a confirmed duplicate. Withhold nominal suggestions for
this query rather than changing the gallery, its labels, or provenance.
"""
import io
from PIL import Image, ImageOps

from . import geometric_duplicates as g
from . import near_duplicates as n
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r

MODES = ("off", "hash", "hash_geometry")
THRESHOLD = 6
MAX_REFERENCES = 128


def fingerprints(im):
    w, height = im.size
    variants = [im, ImageOps.mirror(im),
                *(im.transpose(t) for t in (Image.Transpose.ROTATE_90,
                                            Image.Transpose.ROTATE_180,
                                            Image.Transpose.ROTATE_270)),
                im.crop((w//10, height//10, max(w//10+1, 9*w//10),
                         max(height//10+1, 9*height//10)))]
    return [(n.difference_hash(x), n.perceptual_hash(x)) for x in variants]


def hash_candidate(a, b):
    def near(x, y):
        return any((p ^ q).bit_count() <= THRESHOLD for p, q in zip(x, y))
    # Both directions; same fixed transformed hash family as the copy trial.
    return any(near(a[0], x) for x in b) or any(near(x, b[0]) for x in a)


def geometry_features(im, cv2, detector):
    # Use the same representation as the existing geometry scan, without
    # writing private photographs to temporary files.
    views = []
    for image in (im, ImageOps.mirror(im)):
        gray = image.convert("L")
        gray.thumbnail((g.LONG_EDGE, g.LONG_EDGE), Image.Resampling.LANCZOS)
        stream = io.BytesIO()
        gray.save(stream, format="PNG")
        stream.seek(0)
        views.append(g.features(stream, cv2, detector))
    return views


def screen(fd, query, rows, mode):
    if mode not in MODES:
        r.fail("Unknown development query copy screen")
    result = {"mode": mode, "status": "not_run", "compared_reference_assets": 0,
              "hash_candidates": 0, "geometry_candidates": 0,
              "geometry_featureless_pairs": 0, "candidate_reference_assets": 0,
              "confirmed_duplicates": False, "independence_certified": False}
    if mode == "off":
        return result
    if len(rows) > MAX_REFERENCES:
        r.fail("Query copy screen exceeds reference budget")
    result["status"] = "no_references" if not rows else "no_candidates"
    if not rows:
        return result
    query_hashes = fingerprints(query)
    cv2 = g._opencv() if mode == "hash_geometry" else None
    old_threads = cv2.getNumThreads() if cv2 is not None else None
    try:
        if cv2 is not None:
            cv2.setNumThreads(1)
            detector = cv2.SIFT_create(nfeatures=g.KEYPOINT_LIMIT)
            matcher = cv2.BFMatcher(cv2.NORM_L2)
            qg = geometry_features(query, cv2, detector)
        for row in rows:
            raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "copy-screen reference")
            if len(raw) != row["bytes"]:
                r.fail("Copy-screen reference bytes mismatch")
            v._pin(raw, row["sha256"], "copy-screen reference")
            im = v._image(raw)
            hashed = hash_candidate(query_hashes, fingerprints(im))
            geometric = False
            if cv2 is not None:
                rg = geometry_features(im, cv2, detector)
                # No global hash prefilter. Reflections in both directions.
                pairs = ((qg[0], rg[0]), (qg[0], rg[1]), (qg[1], rg[0]))
                if all(a.descriptors is None or b.descriptors is None for a, b in pairs):
                    result["geometry_featureless_pairs"] += 1
                geometric = any(g.match_features(a, b, cv2, matcher) is not None
                                for a, b in pairs)
            result["compared_reference_assets"] += 1
            result["hash_candidates"] += int(hashed)
            result["geometry_candidates"] += int(geometric)
            result["candidate_reference_assets"] += int(hashed or geometric)
    except Exception as exc:
        if cv2 is not None and isinstance(exc, cv2.error):
            raise h.NasoFieldError("Copy-screen geometry unavailable for input") from None
        raise
    finally:
        if cv2 is not None:
            cv2.setNumThreads(old_threads)
    if result["candidate_reference_assets"]:
        result["status"] = "review_required"
    # No-candidate does not certify independence, e.g. crop, texture,
    # unrelated observation of same individual, or pretraining overlap.
    return result


def screen_context(fd, query, registry, mode, hold_file=None, hold_pin=None, registry_pin=None,
                   *, gallery_rows=()):
    """Screen remaining cleared contextual assets, including school scenes."""
    from . import source_photo_rights_hold as rights
    rows = registry["rows"]
    seeds = {row["record_id"] for row in rows if row["modality"] in r.CONTEXT_MODALITIES}
    if not seeds:
        return None
    if mode != "hash_geometry":
        if any(row["modality"] == r.UNLINKED_CONTEXT for row in rows):
            r.fail("Documentary context queries require the geometry copy screen")
        # Preserve the historical school-only file-query modes. They have
        # no contextual copy-screen result and are not the upload workflow.
        return None
    if hold_file is None or hold_pin is None:
        r.fail("Current rights hold manifest required for documentary context query")
    raw = v._private_read(fd, hold_file, rights.MAX_JSON, "rights hold manifest")
    v._pin(raw, hold_pin, "rights hold manifest")
    held = rights.linked_digital_tokens(rows, rights.read_holds(raw, registry_pin, rows))
    contextual = rights.linked_digital_tokens(rows, seeds)
    already_compared = {row["record_id"] for row in gallery_rows}
    # The registry has already been fully revalidated by reviewed_gallery.
    # Only cleared, image-decodable representatives are eligible; an alias
    # on hold must not be decoded even if its own declaration allows use.
    reference = [row for row in rows if row["record_id"] in contextual
                 and row["record_id"] not in held
                 and row["record_id"] not in already_compared
                 and row["rights_state"] == "verified_declared"
                 and registry["audit"][row["record_id"]]["state"] in
                     ("contextual_candidate", "contextual_visual_reviewed", "candidate", "dev_visual_reviewed")
                 and registry["audit"][row["record_id"]]["image"]["format"] in ("JPEG", "PNG")]
    return screen(fd, query, reference, mode)
