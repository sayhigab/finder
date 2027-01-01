"""Real NOAA school-context copy replay; no model inference or independent test."""
import argparse
import json
from pathlib import Path
import socket
import tempfile
from unittest.mock import patch

from experiments.source_photo_cache_rights_replay import REGISTRY, REG, BOXES, BOX, HOLDS, HOLD
from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_query as single, source_photo_dual_query as dual
from finder_audit import source_photo_registry as r, source_photo_rights_hold as rights
from finder_audit import source_photo_upload as upload

FIGURE = "fig497-000.jpg"
FIGURE_SHA = "cbf85d50bddd63cd18f2a5d970a345413e5d0beccf27e4f1ef8c1f154fb7ffeb"
CONTEXT_SHA = "76125f2d22f98036df9560618abd3ad6a668d825a64de1ba0f9034264955d031"
CACHE = "gallery-cache-current-hold.json"
CACHE_SHA = "eee0e145642761f111120893a025d56e8efbb72519b2842fb5809b25edd154b4"
LEDGER = "d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4"
CORPUS = "e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0"


def run(bank, source, private_parent, knowledge):
    # Restore the exact prior bank separately. The newly located figure is a
    # dependent context query only: never add it to the bank or model gallery.
    with tempfile.TemporaryDirectory(dir=private_parent) as name:
        root = Path(name)
        with v._root_fd(bank) as src, v._root_fd(source) as fig, v._root_fd(root) as dst:
            registry = r.read_input(src, REGISTRY, REG, r.REGISTRY)
            for fname, sha in ((REGISTRY, REG), (BOXES, BOX), (HOLDS, HOLD)):
                raw = v._private_read(src, fname, r.MAX_JSON, "pinned replay metadata")
                v._pin(raw, sha, "pinned replay metadata")
                r.output_file(dst, fname, raw)
            held = rights.linked_digital_tokens(registry["rows"], rights.read_holds(raw, REG, registry["rows"]))
            forbidden = {row["sha256"] for row in registry["rows"] if row["record_id"] in held}
            if len(registry["rows"]) != 85 or len(forbidden) != 1:
                r.fail("Unexpected bank snapshot")
            for row in registry["rows"]:
                raw = v._private_read(src, row["file"], h.MAX_IMAGE_BYTES, "pinned replay original")
                v._pin(raw, row["sha256"], "pinned replay original")
                if len(raw) != row["bytes"]:
                    r.fail("Original length mismatch")
                r.output_file(dst, row["file"], raw)
            known = [row for row in registry["rows"] if row["sha256"] == CONTEXT_SHA]
            if len(known) != 1 or known[0]["modality"] != "natural_underwater_school_context" or CONTEXT_SHA in forbidden:
                r.fail("Known school not available")
            raw = v._private_read(fig, FIGURE, h.MAX_IMAGE_BYTES, "public contextual figure")
            v._pin(raw, FIGURE_SHA, "public contextual figure")
            if len(raw) != 17601 or any(row["sha256"] == FIGURE_SHA for row in registry["rows"]):
                r.fail("Unexpected figure identity")
            cached_bytes = v._private_read(fig, CACHE, dual.cache.MAX_CACHE, "pinned prior gallery cache")
            v._pin(cached_bytes, CACHE_SHA, "pinned prior gallery cache")
            # The full encoder runtime is not needed to test a rejection.
            # Only the runtime-version precondition is isolated; content,
            # pins, registry, boxes, holds and cache shape remain validated.
            cached_versions = h._json(cached_bytes, "pinned prior gallery cache")["runtime_versions"]
            r.output_file(dst, CACHE, cached_bytes)
            # Model prerequisites alone are isolated. Loading either encoder
            # is an assertion failure, not a synthetic prediction.
            r.output_file(dst, "dummy-config.json", b"config")
            r.output_file(dst, "dummy-weights.bin", b"weights")

        old_info, old_image = r.image_info, v._image
        def no_held_info(data):
            if h._digest(data) in forbidden:
                raise AssertionError("Held format inspection")
            return old_info(data)
        def no_held_image(data, *args, **kwargs):
            if h._digest(data) in forbidden:
                raise AssertionError("Held image decode")
            return old_image(data, *args, **kwargs)
        def no_network(*args, **kwargs):
            raise AssertionError("Network call during offline replay")

        common = dict(query_box=[0,0,1000,1000], copy_guard="hash_geometry",
                      input_bytes=raw, holds_file=HOLDS, holds_pin=HOLD)
        args = (root, REGISTRY, REG, BOXES, BOX, None, FIGURE_SHA,
                "dummy-weights.bin", "dummy-config.json")
        dual_args = (*args, "dummy-bio.bin", "dummy-bio.json", r.USAGE)
        opts = dict(root=root, registry=REGISTRY, registry_pin=REG, boxes=BOXES, boxes_pin=BOX,
                    holds_file=HOLDS, holds_pin=HOLD, dino_weights="dummy-weights.bin", dino_config="dummy-config.json",
                    bio_weights="dummy-bio.bin", bio_config="dummy-bio.json", knowledge=knowledge,
                    ledger=knowledge/"taxonomy-identities.json", ledger_pin=LEDGER, corpus_pin=CORPUS, usage=r.USAGE)
        with patch.object(r,"image_info",side_effect=no_held_info), patch.object(v,"_image",side_effect=no_held_image), \
             patch.object(socket.socket,"connect",no_network), patch.object(socket.socket,"connect_ex",no_network), \
             patch.object(socket,"create_connection",no_network), \
             patch.object(dual.cache,"pinned_models",return_value=(None,None,None,None)), \
             patch.object(dual.cache,"versions",return_value=cached_versions), \
             patch.object(h,"_validate_backbone_config_bytes"), patch.object(h,"_validate_backbone_weight_bytes"), \
             patch.object(dual.b,"runtime",side_effect=AssertionError("Unexpected BioCLIP runtime")), \
             patch.object(h,"load_backbone_bytes",side_effect=AssertionError("Unexpected DINO runtime")):
            # The actual photo is a school and must not be declared as a focal
            # individual. This favorable geometry is a counterfactual solely
            # to exercise the downstream copy guard.
            with patch.object(single,"CONFIG_SHA256",h._digest(b"config")):
                dino = single.run(*args,r.USAGE,**common)
            uncached = dual.run(*dual_args,**common)
            cached = dual.run(*dual_args,**common,gallery_cache=CACHE,gallery_cache_sha256=CACHE_SHA)
            result = upload.run(raw,"unambiguous","lateral","absent",[0,0,1000,1000],query_pin=FIGURE_SHA,**opts)
            if cached != uncached or upload.context.nominal_names(uncached) != []:
                r.fail("Dual receipt mismatch")
            if (result["reason"] != "digital_copy_candidate_review_required"
                    or result["documentary_context"]["context_copy_screen_status"] != "review_required"
                    or result["documentary_context"]["candidates"]):
                r.fail("Upload did not withhold documentary candidates")
            for receipt in (dino,uncached,cached,result["query"]):
                if (receipt["reason"] != "digital_copy_candidate_review_required"
                        or receipt["copy_screen"]["status"] != "no_candidates"
                        or receipt["context_copy_screen"]["status"] != "review_required"
                        or receipt["candidate_reference_assets"] != 0):
                    r.fail("Contextual school copy was not blocked")
            if not (uncached["copy_screen"] == dino["copy_screen"] == result["query"]["copy_screen"]
                    and uncached["context_copy_screen"] == dino["context_copy_screen"] == result["query"]["context_copy_screen"]):
                r.fail("Inconsistent screening between entry points")
        return {"schema":"finder-fgb-school-copy-dispatch-dev-v1", "usage":r.USAGE,
                "registry_sha256":REG,"boxes_sha256":BOX,"holds_sha256":HOLD,"cache_sha256":CACHE_SHA,
                "figure_sha256":FIGURE_SHA,"historical_school_sha256":CONTEXT_SHA,
                "gallery_screen":uncached["copy_screen"],"context_screen":uncached["context_copy_screen"],
                "supported_target_taxa":uncached["supported_target_taxa"],"control_reference_assets":uncached["control_reference_assets"],
                "origin":uncached["origin"],"cached_equals_uncached":True,"dino_dual_and_upload_blocked":True,
                "documentary_candidates":0,"held_assets_not_decoded":len(forbidden),"encoder_calls":0,
                "model_artifact_preconditions_stubbed":True,"cache_runtime_preconditions_stubbed":True,"copy_screen_mocked":False,
                "training_performed":False,"scientific_validation":False,"model_eligible":False,"independence_certified":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("bank","source","private_parent","knowledge"):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.bank,a.source,a.private_parent,a.knowledge),indent=2,sort_keys=True))
