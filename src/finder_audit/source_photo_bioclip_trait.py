"""Frozen BioCLIP image-text character alternatives; development ranking, never identification."""
import argparse
import json
from pathlib import Path
from pickle import UnpicklingError
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_bioclip as b
from . import source_photo_parts as p
from . import source_photo_registry as r

SCHEMA = "finder-bioclip-visual-trait-v1"
RULE = "bioclip_two_fixed_english_colour_contrasts_regional_v1"
# No species/genus names and no label-derived absence. Order frozen before
# any real scores. Flank patterns need their own independently reviewed ROI.
CONTRASTS = (
    ("caudal_posterior_margin_colour", "caudal_posterior",
     ("yellow_orange", "A close-up underwater photograph of a fish tail fin with a yellow or orange posterior edge."),
     ("white_light_blue", "A close-up underwater photograph of a fish tail fin with a white or light blue posterior edge.")),
    ("dorsal_margin_colour", "dorsal_margin",
     ("orange_red", "A close-up underwater photograph of a fish dorsal fin with an orange or red margin."),
     ("light_blue_white", "A close-up underwater photograph of a fish dorsal fin with a light blue or white margin.")),
)
CONTEXT_LENGTH = 77
VOCAB_SIZE = 49408


def prompts_pin():
    return h._digest(h._canonical(CONTRASTS).encode("utf-8"))


def checked_vectors(vectors, n):
    if (not isinstance(vectors, np.ndarray) or vectors.shape != (n, b.FEATURES)
            or vectors.dtype != np.float32 or not np.isfinite(vectors).all()
            or np.any(np.abs(np.linalg.norm(vectors.astype(np.float64), axis=1)-1.) > 1e-4)):
        r.fail("Invalid normalized frozen character descriptors")
    return vectors


def text_features(torch, open_clip, model):
    # OpenCLIP's fixed package-local default BPE tokenizer. No caller-supplied
    # prompt, tokenizer path, Hub model, text search or external API.
    prompts = [text for _, _, a, b0 in CONTRASTS for _, text in (a, b0)]
    with torch.inference_mode():
        tokens = open_clip.tokenize(prompts, context_length=CONTEXT_LENGTH)
        if (tuple(tokens.shape) != (len(prompts), CONTEXT_LENGTH) or tokens.dtype != torch.long
                or int(tokens.min().item()) < 0 or int(tokens.max().item()) >= VOCAB_SIZE):
            r.fail("Invalid local tokenizer output")
        text = model.encode_text(tokens.to(device="cpu"), normalize=True).detach().cpu().numpy()
    return checked_vectors(text, len(prompts))


def alternatives(attribute, states, image, text):
    if not isinstance(image, np.ndarray) or image.shape != (b.FEATURES,):
        r.fail("Invalid normalized frozen region descriptor")
    checked_vectors(image[None, :], 1)
    checked_vectors(text, 2)
    first = float(np.dot(image, text[0]))
    second = float(np.dot(image, text[1]))
    if not np.isfinite(first) or not np.isfinite(second):
        r.fail("Invalid image-text contrast affinity")
    if first == second:
        return unknown(attribute, "equal_nominal_affinity")
    # No softmax, numeric threshold, margin/confidence or confirmed state.
    return {"character_id": attribute, "status": "nominal_prompt_ranking_only",
            "condition": "region_observable_declared_not_verified_by_model",
            "ranking": list(states if first > second else reversed(states)),
            "confirmed_state": None, "state": "unknown", "biological_character_confirmed": False}


def unknown(attribute, reason):
    return {"character_id": attribute, "status": "inconclusive", "condition": reason,
            "ranking": [], "confirmed_state": None, "state": "unknown",
            "biological_character_confirmed": False}


def run(root, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin,
        record_id, weights, config, usage, *, hold_file, hold_pin):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    token = v._name(record_id)
    if hold_file is None or hold_pin is None:
        r.fail("Current rights hold manifest and pin required")
    ancillary = [registry, boxes_file, regions_file, hold_file, weights, config]
    if len(set(ancillary)) != len(ancillary):
        r.fail("Distinct ancillary basenames required")
    with v._root_fd(root) as fd:
        # Resolve the exact query identity using pinned metadata before any
        # registry-image inspection or regional crop.
        obj = r.read_input(fd, registry, registry_pin, r.REGISTRY)
        query = next((row for row in obj["rows"] if row["record_id"] == token), None)
        if query is None:
            r.fail("Record is not an approved focal development reference")
        _, rows, boxes, regions, _ = p.reviewed_regions(
            fd, registry, registry_pin, boxes_file, boxes_pin, regions_file, regions_pin, ancillary,
            hold_file=hold_file, hold_pin=hold_pin, query_pin=query["sha256"])
        if token not in boxes:
            r.fail("Record is not an approved focal development reference")
        # Match private record ID only, never use its nominal taxon or known
        # species traits in prompts, scoring or the public result.
        row = next((item for item in rows if item["record_id"] == token), None)
        result = [unknown(character, "both_agreed_visible_regions_required") for character, *_ in CONTRASTS]
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            data, cfg = b.pinned_inputs(fd, weights, config)
            if row is not None:
                focal = p.read_focal(fd, row, boxes[token])
                crops = {part: p.crop_region(focal, regions[token][part]) for part in p.REGIONS}
                if any(image is None for image in crops.values()):
                    r.fail("Region pixel floor changed")
                torch, open_clip = b.runtime()
                model, transform = b.load_bioclip(torch, open_clip, data, cfg)
                del data, cfg
                text = text_features(torch, open_clip, model)
                result = []
                for i, (attribute, region, a, b0) in enumerate(CONTRASTS):
                    image = b.descriptor(torch, model, transform, crops[region])
                    result.append(alternatives(attribute, (a[0], b0[0]), image, text[2*i:2*i+2]))
    return {"schema": SCHEMA, "status": "abstain", "usage": r.USAGE,
            "rule": RULE, "prompts_sha256": prompts_pin(),
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            "rights_hold_manifest_sha256": hold_pin, "regions_sha256": regions_pin,
            "encoder": {"name": b.BIOCLIP, "revision": b.REVISION,
                        "weights_sha256": b.WEIGHTS_SHA256, "config_sha256": b.CONFIG_SHA256},
            "ground_truth_character_labels_supplied": False,
            "biological_character_confirmed": False, "attribute_validated": False,
            "model_eligible": False, "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "confidence": None, "identified_taxon": None,
            "supported_taxonomic_rank": None, "pretraining_overlap": "unknown_not_certified",
            "character_rankings": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256", "regions", "regions-sha256", "holds", "holds-sha256",
                 "record-id", "bioclip-weights", "bioclip-config"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.regions, a.regions_sha256, a.record_id, a.bioclip_weights, a.bioclip_config, a.usage,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Character ranking blocked: invalid private development inputs, pins, or local CPU encoder.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
