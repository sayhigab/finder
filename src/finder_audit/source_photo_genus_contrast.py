"""Offline finite BioCLIP genus prompt contrast; development only, always abstains."""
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
from . import source_photo_bioclip_trait as t
from . import source_photo_query as q
from . import source_photo_registry as r
from . import source_photo_crop_binding as binding

SCHEMA = "finder-source-photo-genus-contrast-v1"
GENERA = ("Abudefduf", "Acanthurus", "Chaetodon", "Haemulon", "Halichoeres",
          "Mugil", "Naso", "Scarus", "Sparisoma", "Stegastes")
FORMATS = ("{genus}", "a photo of {genus}")
PROMPTS = tuple(fmt.format(genus=g) for fmt in FORMATS for g in GENERA)
RULE = "frozen_ten_genus_two_prompt_formats_separate_views_v1"


def prompts_pin():
    return h._digest(h._canonical([GENERA, FORMATS]).encode("utf-8"))


def text_features(torch, open_clip, model):
    # Package-local OpenCLIP tokenizer only; no arbitrary prompt or Hub lookup.
    with torch.inference_mode():
        tokens = open_clip.tokenize(list(PROMPTS), context_length=t.CONTEXT_LENGTH)
        if (tuple(tokens.shape) != (len(PROMPTS), t.CONTEXT_LENGTH) or tokens.dtype != torch.long
                or int(tokens.min().item()) < 0 or int(tokens.max().item()) >= t.VOCAB_SIZE):
            r.fail("Invalid local tokenizer output")
        vectors = model.encode_text(tokens.to(device="cpu"), normalize=True).detach().cpu().numpy()
    return t.checked_vectors(vectors, len(PROMPTS))


def nominal_ranking(image, text):
    if not isinstance(image, np.ndarray) or image.shape != (b.FEATURES,):
        r.fail("Invalid normalized frozen query descriptor")
    t.checked_vectors(image[None, :], 1)
    t.checked_vectors(text, len(GENERA))
    scores = [float(np.dot(image, vector)) for vector in text]
    if not np.isfinite(scores).all():
        r.fail("Invalid finite prompt affinity")
    ordered = sorted(zip(GENERA, scores), key=lambda pair: (-pair[1], pair[0]))
    ranking = []
    for i, (genus, score) in enumerate(ordered):
        # Exact equality only; tied nominal positions share their rank, and
        # alphabetic presentation does not break the tie for identification.
        pos = ranking[-1]["position"] if i and score == ordered[i-1][1] else i+1
        ranking.append({"genus": genus, "position": pos})
    return ranking


def query_preflight(root, query_pin, registry, registry_pin, hold_file, hold_pin, ancillary):
    # Query-only comparators used to have no current rights context.
    # The same pinned metadata-only policy as upload is sufficient here:
    # known held/ambiguous/contextual source identity cannot be scored.
    if (not h._sha(query_pin) or not h._sha(registry_pin) or not h._sha(hold_pin)
            or registry is None or hold_file is None
            or len(set(ancillary + [registry, hold_file])) != len(ancillary) + 2):
        r.fail("Distinct current registry, rights hold and pins required")
    if binding.source_policy(root, registry, registry_pin, hold_file, hold_pin, query_pin, query_pin):
        r.fail("Known documentary context is not a focal query")


def run(root, query_file, query_pin, weights, config, usage, query_box=None, *,
        registry, registry_pin, hold_file, hold_pin):
    if usage != r.USAGE:
        r.fail("Explicit development-only usage required")
    query_preflight(root, query_pin, registry, registry_pin, hold_file, hold_pin,
                    [query_file, weights, config])
    with v._root_fd(root) as fd:
        raw = v._private_read(fd, query_file, h.MAX_IMAGE_BYTES, "development query")
        v._pin(raw, query_pin, "development query")
        im = v._image(raw)
        crop = q.query_crop(im, query_box)
        views = [("whole", im)]
        if crop is not None:
            views.append(("manual_crop", crop))
        with patch.object(socket.socket, "connect", d._network_blocked), \
                patch.object(socket.socket, "connect_ex", d._network_blocked), \
                patch.object(socket, "create_connection", d._network_blocked):
            data, cfg = b.pinned_inputs(fd, weights, config)
            torch, open_clip = b.runtime()
            model, transform = b.load_bioclip(torch, open_clip, data, cfg)
            del data, cfg
            text = text_features(torch, open_clip, model)
            results = []
            for name, image in views:
                vector = b.descriptor(torch, model, transform, image)
                alternatives = []
                for i, fmt in enumerate(FORMATS):
                    part = text[i*len(GENERA):(i+1)*len(GENERA)]
                    alternatives.append({"prompt_format": fmt, "ranking": nominal_ranking(vector, part)})
                results.append({"view": name, "prompt_rankings": alternatives})
    return {"schema": SCHEMA, "status": "abstain", "usage": r.USAGE, "rule": RULE,
            "reason": "finite_unvalidated_prompt_contrast_unknown_rejection_not_validated",
            "prompts_sha256": prompts_pin(), "registry_sha256": registry_pin,
            "rights_hold_manifest_sha256": hold_pin, "rights_authority_certified": False, "candidate_genera": list(GENERA),
            "encoder": {"name": b.BIOCLIP, "revision": b.REVISION,
                        "weights_sha256": b.WEIGHTS_SHA256, "config_sha256": b.CONFIG_SHA256},
            "model_eligible": False, "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "unknown_rejection_validated": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "pretraining_overlap": "unknown_not_certified", "views": results}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # No malformed private token/path disclosure in error text.
        super().error("Invalid development genus contrast arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("query", "query-sha256", "bioclip-weights", "bioclip-config",
                 "registry", "registry-sha256", "holds", "holds-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--query-box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.query, a.query_sha256, a.bioclip_weights, a.bioclip_config,
                     a.usage, a.query_box, registry=a.registry, registry_pin=a.registry_sha256,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Genus contrast blocked: invalid private development inputs, pins, crop, or local CPU encoder.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
