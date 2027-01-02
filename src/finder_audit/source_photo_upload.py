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
from . import source_photo_crop_binding as binding

SCHEMA = "finder-source-photo-upload-dev-v1"
ONNX_SCHEMA = "finder-source-photo-upload-onnx-dev-v1"
FOCAL = ("unambiguous", "context_only", "unknown")
POSE = ("lateral", "oblique", "other", "unknown")
MARKER = ("absent", "present", "unknown")
FIELD_ENVIRONMENT = ("natural_underwater", "surface_uncertain", "controlled", "other", "unknown")


def field_environment_reason(environment, source_environment, bound):
    """Opt-in field workflow; declarations never authenticate the image."""
    if environment is None:
        if source_environment is not None:r.fail("Field mode required for source environment")
        return None
    if environment not in FIELD_ENVIRONMENT or (source_environment is not None and
            (not bound or source_environment not in FIELD_ENVIRONMENT)):
        r.fail("Invalid field environment declaration")
    if environment != "natural_underwater":
        return "field_environment_not_declared_natural_underwater"
    if bound and source_environment != "natural_underwater":
        return "source_environment_not_declared_natural_underwater"
    return None


def field_guidance(reason):
    """Advice about the missing input, not a predicted trait or taxon."""
    return {
        "field_environment_not_declared_natural_underwater":"capture_clear_submerged_view_if_safe",
        "source_environment_not_declared_natural_underwater":"review_unmodified_original_environment",
        "focal_unclear_or_unknown":"choose_one_visible_fish",
        "source_scene_focal_unclear_or_contextual":"choose_one_visible_fish",
        "marker_present_or_unknown":"review_unmodified_original_marker",
        "pose_inadequate_or_unknown":"seek_side_view_of_same_fish_if_safe",
        "manual_focal_box_required":"select_manual_focal_box",
        "manual_focal_box_invalid_or_small":"seek_larger_clear_focal_view_if_safe",
        "source_native_focal_geometry_invalid_or_small":"seek_larger_clear_focal_view_if_safe",
        "declared_focal_geometry_pass":"review_missing_diagnostic_regions_if_available",
    }.get(reason,"review_input")


def declaration_reason(focal, pose, marker, box):
    """Refuse incomplete declarations without inspecting image content."""
    if focal not in FOCAL or pose not in POSE or marker not in MARKER:
        r.fail("Invalid focal declaration")
    if focal != "unambiguous":
        return "focal_unclear_or_unknown"
    if marker != "absent":
        return "marker_present_or_unknown"
    if pose not in ("lateral", "oblique"):
        return "pose_inadequate_or_unknown"
    if box is None:
        return "manual_focal_box_required"
    return None


def assess(raw, focal, pose, marker, box):
    """Check a declared focal, not fish presence or the truth of the declaration."""
    if type(raw) is not bytes or not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
        r.fail("One bounded image required")
    reason = declaration_reason(focal, pose, marker, box)
    if reason is not None:
        return reason
    im = v._image(raw)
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
        gallery_cache=None, gallery_cache_pin=None, top_k=3,
        source_raw=None, source_pin=None, source_rect=None, source_focal=None,
        field_environment=None, source_environment=None, onnx_graph=None):
    if usage != r.USAGE or type(top_k) is not int or not 1 <= top_k <= q.MAX_K:
        r.fail("Explicit development usage and bounded candidate count required")
    if onnx_graph is not None:
        v._name(onnx_graph)
        if any(x is not None for x in (dino_weights, dino_config, bio_weights, bio_config,
                                       gallery_cache, gallery_cache_pin)):
            r.fail("ONNX-only upload cannot use dual artifacts or cache")
    elif any(x is None for x in (dino_weights, dino_config, bio_weights, bio_config)):
        r.fail("Complete dual artifacts required")
    v._name(holds_file)
    if not h._sha(holds_pin):
        r.fail("Pinned current rights hold manifest required")
    if type(raw) is not bytes or not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
        r.fail("One bounded image required")
    if query_pin is not None:
        v._pin(raw, query_pin, "development query")
    bound = any(x is not None for x in (source_raw, source_pin, source_rect, source_focal))
    inference_raw, inference_pin, inference_box = raw, query_pin, box
    source_status = "original_context_not_provided"
    query_preflight_checked = False
    field_reason=field_environment_reason(field_environment,source_environment,bound)
    if field_environment is not None:
        # Reject invalid declarations even if their environment would abstain.
        declaration_reason(focal,pose,marker,box)
    if bound:
        if (any(x is None for x in (source_raw,source_pin,source_rect,source_focal))
                or source_focal not in FOCAL or type(source_raw) is not bytes
                or not 0<len(source_raw)<=h.MAX_IMAGE_BYTES or type(raw) is not bytes
                or not 0<len(raw)<=h.MAX_IMAGE_BYTES):
            r.fail("Complete bounded source crop provenance required")
        v._pin(source_raw,source_pin,"source original")
    if field_reason is not None:
        # A failed field declaration neither opens pixels nor reads gallery
        # metadata; a bound original is explicitly not pixel-verified.
        reason=field_reason
        if bound:source_status="original_context_not_checked_due_to_environment"
    elif bound:
        known_context=binding.source_policy(root,registry,registry_pin,holds_file,holds_pin,source_pin,h._digest(raw))
        query_preflight_checked = True
        source_size,crop_size,rect=binding.verify_pixels(raw,source_raw,source_pin,source_rect)
        source_status="exact_native_crop_verified"
        reason=assess(raw,focal,pose,marker,box)
        if source_focal!="unambiguous" or known_context:
            reason="source_scene_focal_unclear_or_contextual"
        elif reason=="declared_focal_geometry_pass":
            mapped=binding.map_focal(box,source_size,crop_size,rect)
            if mapped is None:
                reason="source_native_focal_geometry_invalid_or_small"
            else:
                reason=assess(source_raw,source_focal,pose,marker,mapped)
                # The original source identity, rather than its new crop
                # hash, is used for both retrieval and provenance exclusion.
                inference_raw,inference_pin,inference_box=source_raw,source_pin,mapped
    else:
        reason=declaration_reason(focal,pose,marker,box)
        if reason is None:
            # A valid declaration authorizes geometry inspection only after
            # the exact input identity is checked against pinned metadata.
            # A rejected declaration needs neither metadata nor a decoder.
            actual_pin=h._digest(raw)
            known_context=binding.source_policy(root,registry,registry_pin,holds_file,holds_pin,actual_pin,actual_pin)
            query_preflight_checked=True
            reason=("source_scene_focal_unclear_or_contextual" if known_context
                    else assess(raw,focal,pose,marker,box))
    passed = reason == "declared_focal_geometry_pass"
    query = documentary = None
    if passed:
        # No query or intermediate receipt is copied to the registry. No
        # historical/off switch here; the default copy guard is mandatory.
        if onnx_graph is None:
            query = dual.run(root, registry, registry_pin, boxes, boxes_pin, None, inference_pin,
                             dino_weights, dino_config, bio_weights, bio_config,
                             usage, top_k, inference_box, gallery_cache, gallery_cache_pin,
                             "hash_geometry", inference_raw, holds_file, holds_pin)
            reader = context.from_receipt_bytes
        else:
            query = q.run(root, registry, registry_pin, boxes, boxes_pin, None, inference_pin,
                          None, None, usage, top_k, inference_box, "hash_geometry",
                          inference_raw, holds_file, holds_pin, onnx_graph=onnx_graph)
            reader = context.from_onnx_receipt_bytes
        receipt = (json.dumps(query, sort_keys=True, indent=2, allow_nan=False)+"\n").encode("utf-8")
        documentary = reader(receipt, h._digest(receipt), knowledge, ledger, ledger_pin, corpus_pin)
    result = {"schema": ONNX_SCHEMA if onnx_graph is not None else SCHEMA, "usage": r.USAGE, "status": "abstain",
            "reason": query["reason"] if passed else reason,
            "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "unknown_rejection_validated": False,
            "intake": {"status": "declaration_passed" if passed else "review_required",
                       "reason": reason, "review_source": "single_operator_declaration_not_authenticated",
                       "fish_presence_verified": False, "focal_identity_verified": False,
                       "geometry_rule": "manual_oriented_box_area5_min160x90",
                       "source_crop_provenance":source_status,
                       "source_context_certified":False,
                       "rights_hold_manifest_sha256": holds_pin if passed else None,
                       "declared_rights_hold_checked": passed, "query_rights_preflight_checked":query_preflight_checked,
                       "rights_authority_certified": False},
            "query": query, "documentary_context": documentary}
    if field_environment is not None:
        result["intake"]["field_capture"]={"environment_declaration":field_environment,
            "source_environment_declaration":source_environment,
            "field_environment_verified":False,"guidance_code":field_guidance(reason)}
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "holds", "holds-sha256",
                 "ledger-sha256", "corpus-sha256"):
        p.add_argument("--"+name, required=True)
    for name in ("dino-weights", "dino-config", "bioclip-weights", "bioclip-config"):
        p.add_argument("--"+name)
    p.add_argument("--onnx-graph", help="Choose the exact local FP32 DINOv2 graph instead of all dual artifacts")
    p.add_argument("--knowledge", type=Path, required=True)
    p.add_argument("--species-ledger", type=Path, required=True)
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    p.add_argument("--focal", choices=FOCAL, default="unknown")
    p.add_argument("--pose", choices=POSE, default="unknown")
    p.add_argument("--marker", choices=MARKER, default="unknown")
    p.add_argument("--query-box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    p.add_argument("--query-sha256", help="Optional independent pin for the stdin image")
    p.add_argument("--source-file", help="Optional private original basename for an exact native crop on stdin")
    p.add_argument("--source-sha256")
    p.add_argument("--source-rect", type=int, nargs=4, metavar=("X0","Y0","X1","Y1"), help="Half-open oriented native pixels")
    p.add_argument("--source-focal", choices=FOCAL)
    p.add_argument("--field-environment", choices=FIELD_ENVIRONMENT, help="Opt in to declared natural field capture; unknown blocks")
    p.add_argument("--source-environment", choices=FIELD_ENVIRONMENT, help="Required natural environment declaration for a bound original in field mode")
    p.add_argument("--gallery-cache")
    p.add_argument("--gallery-cache-sha256")
    p.add_argument("--top-k", type=int, choices=range(1,q.MAX_K+1), default=3)
    a = p.parse_args(argv)
    try:
        if sys.stdin.isatty():
            p.error("Provide a single JPEG or PNG via binary stdin")
        raw = sys.stdin.buffer.read(h.MAX_IMAGE_BYTES + 1)
        source_raw=None
        source_args=(a.source_file,a.source_sha256,a.source_rect,a.source_focal)
        if any(x is not None for x in source_args):
            if any(x is None for x in source_args) or not h._sha(a.source_sha256):
                r.fail("Complete source crop arguments required")
            with v._root_fd(a.private_root) as fd:
                source_raw=v._private_read(fd,a.source_file,h.MAX_IMAGE_BYTES,"source original")
        out = run(raw, a.focal, a.pose, a.marker, a.query_box, root=a.private_root,
                  registry=a.registry, registry_pin=a.registry_sha256, boxes=a.boxes,
                  boxes_pin=a.boxes_sha256, holds_file=a.holds, holds_pin=a.holds_sha256,
                  dino_weights=a.dino_weights, dino_config=a.dino_config,
                  bio_weights=a.bioclip_weights, bio_config=a.bioclip_config,
                  knowledge=a.knowledge, ledger=a.species_ledger, ledger_pin=a.ledger_sha256,
                  corpus_pin=a.corpus_sha256, usage=a.usage, query_pin=a.query_sha256,
                  gallery_cache=a.gallery_cache, gallery_cache_pin=a.gallery_cache_sha256, top_k=a.top_k,
                  source_raw=source_raw,source_pin=a.source_sha256,source_rect=a.source_rect,source_focal=a.source_focal,
                  field_environment=a.field_environment, source_environment=a.source_environment,
                  onnx_graph=a.onnx_graph)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Development upload blocked: invalid input, local artifacts, or documentary receipt.", file=sys.stderr)
        return 2
    print(json.dumps(out, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
