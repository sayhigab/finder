"""Offline pinned finite-catalog BioCLIP contrast; nominal lineage, always abstains."""
import json
from pathlib import Path
from pickle import UnpicklingError
import re
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_bioclip as b
from . import source_photo_bioclip_trait as t
from . import source_photo_genus_contrast as g
from . import source_photo_query as q
from . import source_photo_registry as r

SCHEMA = "finder-source-photo-catalog-genus-contrast-v1"
CATALOG_SCHEMA = "finder-finite-genus-catalog-v1"
RULE = "pinned_finite_genus_catalog_two_prompt_formats_separate_views_v1"
MAX_CATALOG_BYTES = 1_048_576
MAX_GENERA = 512
MAX_NAME_CHARS = 80
BATCH = 16
NAME = re.compile(r"[A-Z][a-z]+", re.ASCII)
SOURCES = {"noronha-schmid-2020", "noronha-soto-2001"}
FIELDS = {"name", "aphia_id", "family_name", "family_aphia_id", "source_checklists", "predeclared_contrast"}


def valid_id(value):
    return type(value) is int and value > 0


def valid_name(value):
    return isinstance(value, str) and len(value) <= MAX_NAME_CHARS and NAME.fullmatch(value) is not None


def catalog(data):
    obj = h._json(data, "finite genus catalog")
    if (set(obj) != {"schema", "usage", "genera", "catalog_note"}
            or obj["schema"] != CATALOG_SCHEMA or obj["usage"] != r.USAGE
            or not isinstance(obj["catalog_note"], str) or not obj["catalog_note"].strip()
            or len(obj["catalog_note"]) > 500 or not obj["catalog_note"].isprintable()
            or not isinstance(obj["genera"], list)
            or not 1 <= len(obj["genera"]) <= MAX_GENERA):
        r.fail("Invalid bounded finite genus catalog")
    rows = obj["genera"]
    ids, family_ids, families = set(), {}, {}
    previous = ""
    for row in rows:
        if not isinstance(row, dict) or set(row) != FIELDS:
            r.fail("Invalid finite genus catalog row fields")
        name, aid, family, fid = (row[key] for key in ("name", "aphia_id", "family_name", "family_aphia_id"))
        sources, contrast = row["source_checklists"], row["predeclared_contrast"]
        if (not valid_name(name) or not valid_name(family) or not valid_id(aid) or not valid_id(fid)
                or not isinstance(sources, list) or any(not isinstance(s, str) or s not in SOURCES for s in sources)
                or sources != sorted(set(sources)) or type(contrast) is not bool or not (sources or contrast)
                or name <= previous or aid in ids
                or families.get(family, fid) != fid or family_ids.get(fid, family) != family):
            r.fail("Invalid or conflicting finite genus catalog metadata")
        previous = name
        ids.add(aid)
        families[family] = fid
        family_ids[fid] = family
    if ids.intersection(family_ids):
        r.fail("AphiaID cannot be both a genus and family in the catalog")
    return rows


def text_features(torch, open_clip, model, names):
    results = []
    # Format-major fixed batches of 16. No metadata from catalog_note, family,
    # source, or ID reaches the tokenizer; only validated single genus names.
    with torch.inference_mode():
        for fmt in g.FORMATS:
            chunks = []
            for start in range(0, len(names), BATCH):
                prompts = [fmt.format(genus=name) for name in names[start:start+BATCH]]
                tokens = open_clip.tokenize(prompts, context_length=t.CONTEXT_LENGTH)
                if (tuple(tokens.shape) != (len(prompts), t.CONTEXT_LENGTH) or tokens.dtype != torch.long
                        or int(tokens.min().item()) < 0 or int(tokens.max().item()) >= t.VOCAB_SIZE):
                    r.fail("Invalid local tokenizer output")
                vectors = model.encode_text(tokens.to(device="cpu"), normalize=True).detach().cpu().numpy()
                chunks.append(t.checked_vectors(vectors, len(prompts)))
            results.append(t.checked_vectors(np.concatenate(chunks, axis=0), len(names)))
    return results


def nominal_ranking(image, text, rows):
    if not isinstance(image, np.ndarray) or image.shape != (b.FEATURES,):
        r.fail("Invalid normalized frozen query descriptor")
    t.checked_vectors(image[None, :], 1)
    t.checked_vectors(text, len(rows))
    scores = [float(np.dot(image, vector)) for vector in text]
    if not np.isfinite(scores).all():
        r.fail("Invalid finite prompt affinity")
    ordered = sorted(zip(rows, scores), key=lambda pair: (-pair[1], pair[0]["name"]))
    ranking = []
    for i, (row, score) in enumerate(ordered):
        pos = ranking[-1]["position"] if i and score == ordered[i-1][1] else i+1
        ranking.append({"genus": row["name"], "genus_aphia_id": row["aphia_id"], "position": pos,
                        "family_name": row["family_name"], "family_aphia_id": row["family_aphia_id"]})
    return ranking


def run(root, query_file, query_pin, catalog_file, catalog_pin, weights, config, usage, query_box=None, *,
        registry, registry_pin, hold_file, hold_pin):
    if usage != r.USAGE:
        r.fail("Explicit development-only usage required")
    g.query_preflight(root, query_pin, registry, registry_pin, hold_file, hold_pin,
                      [query_file, catalog_file, weights, config])
    with v._root_fd(root) as fd:
        data = v._private_read(fd, catalog_file, MAX_CATALOG_BYTES, "finite genus catalog")
        v._pin(data, catalog_pin, "finite genus catalog")
        rows = catalog(data)
        names = [row["name"] for row in rows]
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
            text = text_features(torch, open_clip, model, names)
            results = []
            for name, image in views:
                vector = b.descriptor(torch, model, transform, image)
                alternatives = [{"prompt_format": fmt, "ranking": nominal_ranking(vector, part, rows)}
                                for fmt, part in zip(g.FORMATS, text)]
                results.append({"view": name, "prompt_rankings": alternatives})
    return {"schema": SCHEMA, "status": "abstain", "usage": r.USAGE, "rule": RULE,
            "reason": "finite_unvalidated_prompt_contrast_unknown_rejection_not_validated",
            "catalog_sha256": catalog_pin, "registry_sha256": registry_pin,
            "rights_hold_manifest_sha256": hold_pin, "rights_authority_certified": False, "catalog_authenticity_certified": False,
            "candidate_genus_count": len(rows), "documentary_family_count": len({row["family_aphia_id"] for row in rows}),
            "family_rule": "catalog_lineage_of_nominal_genus_not_family_inference", "text_batch_size": BATCH,
            "encoder": {"name": b.BIOCLIP, "revision": b.REVISION,
                        "weights_sha256": b.WEIGHTS_SHA256, "config_sha256": b.CONFIG_SHA256},
            "model_eligible": False, "training_performed": False, "scientific_validation": False,
            "independence_certified": False, "unknown_rejection_validated": False,
            "confidence": None, "identified_taxon": None, "supported_taxonomic_rank": None,
            "pretraining_overlap": "unknown_not_certified", "views": results}


def main(argv=None):
    parser = g.Parser(description=__doc__)
    parser.add_argument("--private-root", type=Path, required=True)
    for name in ("query", "query-sha256", "catalog", "catalog-sha256", "bioclip-weights", "bioclip-config",
                 "registry", "registry-sha256", "holds", "holds-sha256"):
        parser.add_argument("--"+name, required=True)
    parser.add_argument("--usage", choices=[r.USAGE], required=True)
    parser.add_argument("--query-box", type=int, nargs=4, metavar=("X0", "Y0", "X1", "Y1"))
    a = parser.parse_args(argv)
    try:
        result = run(a.private_root, a.query, a.query_sha256, a.catalog, a.catalog_sha256,
                     a.bioclip_weights, a.bioclip_config, a.usage, a.query_box,
                     registry=a.registry, registry_pin=a.registry_sha256,
                     hold_file=a.holds, hold_pin=a.holds_sha256)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError, UnpicklingError, AttributeError, MemoryError):
        print("Catalog contrast blocked: invalid private inputs, catalog, pins, crop, or local CPU encoder.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
