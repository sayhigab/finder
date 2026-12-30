"""Offline development-only extractor for the experimental Stegastes reference benchmark."""
import argparse
import io
import json
import os
from pathlib import Path
import re
import secrets
import socket
import sys
from unittest.mock import patch
import warnings

import numpy as np
from PIL import Image

from . import naso_field_head as h
from . import naso_field_views as v
from . import stegastes_reference as r

PREFIX = "finder-stegastes-development-"
ROOT_NAME = "stegastes-development"
RULE = {
    "schema": PREFIX + "extraction-rule-v1",
    "stage": "development",
    "view": "reviewed_natural_opaque_full_frame",
    "encoder": r.SPEC["encoder"],
    "crop": "none_aspect_preserving_letterbox",
    "metadata": "no_exif_xmp_iptc_location_comment_or_text_metadata",
    "pixels": "no_context_markers_text_or_overlays_declared_by_independent_review",
    "source_assets": "unique_independently_reviewed",
    "max_rows": r.MAX_ROWS,
}
MANIFEST_FLAGS = ("independently_reviewed", "before_scores", "groups_complete",
                  "licenses_checked", "labels_reviewed")
IMAGE_FLAGS = ("natural_focal_reviewed", "full_frame_reviewed", "opaque_rgb_reviewed",
               "no_text_or_context_markers_reviewed", "metadata_and_location_removed_reviewed")
BASE_ROW = ("label", "source", "date", "country", "asset", "image_sha256", *r.GROUPS)
RESERVED = re.compile(r"(?:^|[-_.])(?:validation|val|calibration|cal|test|heldout|holdout|reserved)(?:$|[-_.])",
                      re.I)


def dev_name(value):
    name = v._name(value)
    if not name.startswith("dev-") or RESERVED.search(name):
        r.fail("Only explicitly development-scoped basenames allowed")
    return name


def root_path(value):
    path = Path(value)
    if path.name != ROOT_NAME or any(RESERVED.search(p) for p in path.parts[1:]):
        r.fail("Use the dedicated development-only private root")
    return path


def json_bytes(obj):
    return (h._canonical(obj) + "\n").encode("utf-8")


def source_rows(raw):
    obj = h._json(raw, "development source manifest")
    r.keys(obj, ("schema", "stage", "protocol", "rule", "group_domain", "rows",
                 "external_collection", *MANIFEST_FLAGS))
    r.exact(obj["schema"], PREFIX + "source-v1")
    r.exact(obj["stage"], "development")
    r.exact(obj["rule"], RULE)
    if (any(obj[key] is not True for key in MANIFEST_FLAGS)
            or obj["external_collection"] is not False
            or not isinstance(obj["rows"], list) or not 1 <= len(obj["rows"]) <= r.MAX_ROWS):
        r.fail("Incomplete reviewed development declaration")
    reference = {k: obj[k] for k in ("stage", "protocol", "group_domain", "external_collection",
                                      *MANIFEST_FLAGS)}
    reference.update(schema=r.PREFIX + "manifest-v1", rows=[])
    asset_sources, image_names = set(), set()
    for row in obj["rows"]:
        r.keys(row, (*BASE_ROW, "source_asset", "image", "image_bytes", "role", "family",
                     "genus", "genus_reference", *IMAGE_FLAGS))
        genus = row["genus"]
        if (row["role"] != "development" or row["family"] != "Pomacentridae"
                or not isinstance(genus, str) or re.fullmatch(r"[A-Z][a-z]+", genus) is None
                or row["label"] != ("stegastes" if genus == "Stegastes" else "other_pomacentridae")
                or not r.text(row["genus_reference"])
                or not h._sha(row["asset"]) or not h._sha(row["source_asset"])
                or type(row["image_bytes"]) is not int or not 0 < row["image_bytes"] <= h.MAX_IMAGE_BYTES
                or any(row[k] is not True for k in IMAGE_FLAGS)):
            r.fail("Incomplete focal, taxonomy, image or development review")
        name = dev_name(row["image"])
        if name not in ("dev-" + row["asset"] + ".jpg", "dev-" + row["asset"] + ".png"):
            r.fail("Image basename must bind the development asset HMAC and supported format")
        if row["source_asset"] in asset_sources or name in image_names:
            r.fail("Duplicate source asset or image basename")
        asset_sources.add(row["source_asset"])
        image_names.add(name)
        base = {k: row[k] for k in BASE_ROW}
        # Structural preflight uses unique internal placeholders solely to run
        # the published manifest validator, never emitted or treated as vectors.
        base["embedding_sha256"] = h._digest(("not-extracted:" + row["asset"]).encode("utf-8"))
        reference["rows"].append(base)
    parsed = r.read_manifest(json_bytes(reference), "development")
    r.representatives(parsed, "development")
    return obj["rows"], reference


def approval(fd, args):
    obj = h._json(r.pin_read(fd, args.approval, args.approval_sha256), "development extraction approval")
    r.keys(obj, ("schema", "stage", "rule", "protocol", "source_manifest_sha256", "evidence_sha256",
                 "approval_effective", "independent_review", "feature_extraction_approved",
                 "development_only_no_reserved_access"))
    r.exact({k: obj[k] for k in ("schema", "stage", "rule", "protocol", "approval_effective",
                                  "independent_review", "feature_extraction_approved",
                                  "development_only_no_reserved_access")},
            {"schema": PREFIX + "approval-v1", "stage": "development", "rule": RULE, "protocol": r.SPEC,
             "approval_effective": True, "independent_review": True, "feature_extraction_approved": True,
             "development_only_no_reserved_access": True})
    if not h._sha(obj["source_manifest_sha256"]) or not h._sha(obj["evidence_sha256"]):
        r.fail("Missing independently pinned source or evidence")
    r.pin_read(fd, args.evidence, obj["evidence_sha256"], v.MAX_EVIDENCE)
    return obj["source_manifest_sha256"]


def verify_image(raw, row):
    if len(raw) != row["image_bytes"] or h._digest(raw) != row["image_sha256"]:
        r.fail("Development image digest or size differs from review")
    # Reuse bounded RGB/alpha/transparency/format validator; do not retain
    # decoded pixels or feed metadata to the frozen encoder.
    h._decode_rgb_bytes(raw)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        with Image.open(io.BytesIO(raw)) as image:
            expected = "JPEG" if row["image"].endswith(".jpg") else "PNG"
            harmless = {"jfif", "jfif_version", "jfif_unit", "jfif_density", "dpi"} if expected == "JPEG" else set()
            if (image.format != expected or image.getexif()
                    or set(image.info) - harmless
                    or any(tag != "APP0" or not data.startswith(b"JFIF\x00")
                           for tag, data in getattr(image, "applist", []))):
                r.fail("Development image contains metadata or format mismatch")
    # File-level inspection is not OCR or independent context/label review.


def blocked(*args, **kwargs):
    raise RuntimeError("Network disabled during local extraction")


def load_encoder(fd, weights, config):
    config_data = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
    weight_data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
    return h.load_backbone_bytes(weight_data, config_data)


def encode_vector(model, raw):
    vector = h.encode_image_bytes(model, raw)
    if (not isinstance(vector, np.ndarray) or vector.shape != (h.FEATURES,)
            or vector.dtype != np.float32 or not np.isfinite(vector).all()
            or not np.isfinite(np.linalg.norm(vector.astype(np.float64)))
            or np.linalg.norm(vector.astype(np.float64)) <= 0):
        r.fail("Invalid frozen CLS vector")
    return vector.tolist()


def atomic_file(fd, name, data):
    temp = ".finder-dev-" + secrets.token_hex(16)
    created = False
    try:
        f = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
        created = True
        with os.fdopen(f, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temp, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
    finally:
        if created:
            os.unlink(temp, dir_fd=fd)


def output_pair(fd, name, manifest, features):
    # Exclusive directory; complete files linked individually. Manifest last
    # acts as completion marker. An interrupted directory is never reused.
    os.mkdir(name, 0o700, dir_fd=fd)
    child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
    try:
        v._private_mode(os.fstat(child), "Development output directory")
        atomic_file(child, "dev-features.json", features)
        atomic_file(child, "dev-manifest.json", manifest)
        os.fsync(child)
        os.fsync(fd)
    finally:
        os.close(child)


def run(args):
    root = root_path(args.private_root)
    names = [dev_name(getattr(args, field)) for field in
             ("approval", "evidence", "source_manifest", "weights", "config", "output")]
    if len(set(names)) != len(names):
        r.fail("Distinct development artifact basenames required")
    with v._root_fd(root) as fd:
        if v._exists_at(fd, args.output):
            r.fail("Development output must not exist")
        manifest_pin = approval(fd, args)
        source, reference = source_rows(r.pin_read(fd, args.source_manifest, manifest_pin))
        if set(names) & {row["image"] for row in source}:
            r.fail("Development imagery and ancillary files must be distinct")
        # Validate approvals and metadata before weights or images are opened.
        with patch.object(socket.socket, "connect", blocked), patch.object(socket, "create_connection", blocked):
            model = load_encoder(fd, args.weights, args.config)
            features = []
            for row, ref_row in zip(source, reference["rows"]):
                raw = v._private_read(fd, row["image"], h.MAX_IMAGE_BYTES, "development image")
                verify_image(raw, row)
                vector = encode_vector(model, raw)
                ref_row["embedding_sha256"] = h._digest(h._canonical(vector).encode("utf-8"))
                features.append({"asset": row["asset"], "image_sha256": row["image_sha256"], "vector": vector})
        manifest_bytes = json_bytes(reference)
        manifest_hash = h._digest(manifest_bytes)
        feature_bytes = json_bytes({"schema": r.PREFIX + "features-v1", "manifest_sha256": manifest_hash,
                                    "encoder": r.SPEC["encoder"], "rows": features})
        if len(manifest_bytes) > r.MAX_MANIFEST or len(feature_bytes) > r.MAX_FEATURES:
            r.fail("Development output too large")
        # Full compatibility and duplicate vector checks, prior to writing.
        ref = r.read_manifest(manifest_bytes, "development")
        r.read_features(feature_bytes, ref, manifest_hash)
        _, support = r.representatives(ref, "development")
        output_pair(fd, args.output, manifest_bytes, feature_bytes)
        return {"manifest_sha256": manifest_hash, "features_sha256": h._digest(feature_bytes),
                "support": support}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("approval", "approval-sha256", "evidence", "source-manifest", "weights", "config", "output"):
        p.add_argument("--" + name, required=True)
    args = p.parse_args(argv)
    try:
        result = run(args)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            KeyError, ImportError, Warning, SyntaxError):
        print("Development extraction blocked: private paths, reviewed declarations, pins, images or encoder.",
              file=sys.stderr)
        return 2
    print(json.dumps({"schema": PREFIX + "aggregate-v1", "stage": "development", **result,
                      "weights_adjusted": False, "training_performed": False, "model_eligible": False,
                      "confidence": None, "scientific_validation": False,
                      "review_status": "externally_declared_not_authenticated",
                      "reference_approval_created": False},
                     indent=2, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
