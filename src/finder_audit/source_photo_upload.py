"""One-step offline developmental photo intake, nominal lists and documentary context."""
import argparse
import json
from pathlib import Path
from pickle import UnpicklingError
import sys

from . import source_photo_candidate_context as context
from . import source_photo_dual_query as dual
from . import source_photo_query as q
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r

SCHEMA = "finder-source-photo-upload-dev-v1"
FOCAL = ("unambiguous", "context_only", "unknown")
POSE = ("lateral", "oblique", "other", "unknown")
MARKER = ("absent", "present", "unknown")


def assess(raw, focal, pose, marker, box):
    """Check a declared focal, not fish presence or the truth of the declaration."""
    if type(raw) is not bytes or not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
        r.fail("One bounded image required")
    if focal not in FOCAL or pose not in POSE or marker not in MARKER:
        r.fail("Invalid focal declaration")
    im = v._image(raw)
    if focal != "unambiguous":
        return "focal_unclear_or_unknown"
    if marker != "absent":
        return "marker_present_or_unknown"
    if pose not in ("lateral", "oblique"):
        return "pose_inadequate_or_unknown"
    if box is None:
        return "manual_focal_box_required"
    # Reuse the existing geometric rules, never infer a box from a score.
    try:
        q.query_crop(im, box)
    except h.NasoFieldError as exc:
        if str(exc) in ("Invalid normalized manual query box", "Box crop below pixel floor"):
            return "manual_focal_box_invalid_or_small"
        raise
    return "declared_focal_geometry_pass"


def run(raw, focal, pose, marker, box, *, root, registry, registry_pin,
        boxes, boxes_pin, holds_file, holds_pin, dino_weights, dino_config, bio_weights, bio_config,
        knowledge, ledger, ledger_pin, corpus_pin, usage, query_pin=None,
        gallery_cache=None, gallery_cache_pin=None, top_k=3):
    if usage != r.USAGE or type(top_k) is not int or not 1 <= top_k <= q.MAX_K:
        r.fail("Explicit development usage and bounded candidate count required")
    v._name(holds_file)
    if not h._sha(holds_pin):
        r.fail("Pinned current rights hold manifest required")
    if query_pin is not None:
        if type(raw) is not bytes or not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
            r.fail("One bounded image required")
        v._pin(raw, query_pin, "development query")
    reason = assess(raw, focal, pose, marker, box)
    passed = reason == "declared_focal_geometry_pass"
    query = documentary = None
    if passed:
        # No query or intermediate receipt is copied to the registry. No
        # historical/off switch here; the default copy guard is mandatory.
        query = dual.run(root, registry, registry_pin, boxes, boxes_pin, None, query_pin,
                         dino_weights, dino_config, bio_weights, bio_config,
                         usage, top_k, box, gallery_cache, gallery_cache_pin,
                         "hash_geometry", raw, holds_file, holds_pin)
        receipt = (json.dumps(query, sort_keys=True, indent=2, allow_nan=False)+"\n").encode("utf-8")
        documentary = context.from_receipt_bytes(
            receipt, h._digest(receipt), knowledge, ledger, ledger_pin, corpus_pin)
    return {"schema": SCHEMA, "usage": r.USAGE, "status": "abstain",
            "reason": query["reason"] if passed else reason,
            "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "unknown_rejection_validated": False,
            "intake": {"status": "declaration_passed" if passed else "review_required",
                       "reason": reason, "review_source": "single_operator_declaration_not_authenticated",
                       "fish_presence_verified": False, "focal_identity_verified": False,
                       "geometry_rule": "manual_oriented_box_area5_min160x90",
                       "rights_hold_manifest_sha256": holds_pin if passed else None,
                       "declared_rights_hold_checked": passed, "rights_authority_certified": False},
            "query": query, "documentary_context": documentary}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256",
                 "dino-weights", "dino-config", "bioclip-weights", "bioclip-config",
                 "ledger-sha256", "corpus-sha256"):
        p.add_argument("--"+name, required=True)
    p.add_argument("--knowledge", type=Path, required=True)
    p.add_argument("--species-ledger", type=Path, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    p.add_argument("--focal", choices=FOCAL, default="unknown")
    p.add_argument("--pose", choices=POSE, default="unknown")
    p.add_argument("--marker", choices=MARKER, default="unknown")
    p.add_argument("--query-box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    p.add_argument("--query-sha256", help="Optional independent pin for the stdin image")
    p.add_argument("--gallery-cache")
    p.add_argument("--gallery-cache-sha256")
    p.add_argument("--top-k", type=int, choices=range(1,q.MAX_K+1), default=3)
    a = p.parse_args(argv)
    try:
        if sys.stdin.isatty():
            p.error("Provide a single JPEG or PNG via binary stdin")
        raw = sys.stdin.buffer.read(h.MAX_IMAGE_BYTES + 1)
        out = run(raw, a.focal, a.pose, a.marker, a.query_box, root=a.private_root,
                  registry=a.registry, registry_pin=a.registry_sha256, boxes=a.boxes,
                  boxes_pin=a.boxes_sha256, holds_file=a.holds, holds_pin=a.holds_sha256,
                  dino_weights=a.dino_weights, dino_config=a.dino_config,
                  bio_weights=a.bioclip_weights, bio_config=a.bioclip_config,
                  knowledge=a.knowledge, ledger=a.species_ledger, ledger_pin=a.ledger_sha256,
                  corpus_pin=a.corpus_sha256, usage=a.usage, query_pin=a.query_sha256,
                  gallery_cache=a.gallery_cache, gallery_cache_pin=a.gallery_cache_sha256, top_k=a.top_k)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Development upload blocked: invalid input, local artifacts, or documentary receipt.", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
