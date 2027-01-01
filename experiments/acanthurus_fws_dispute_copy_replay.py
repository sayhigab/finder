"""Replay transformed copies of a previously reviewed disputed USFWS photo.

Private pinned sources only. No model loading, new gallery, or evaluation of species.
"""
import argparse
import io
import json
from pathlib import Path
import socket
import tempfile
from unittest.mock import patch

from PIL import Image, ImageOps
from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_query as single, source_photo_dual_query as dual
from finder_audit import source_photo_registry as r, source_photo_retrieval as retrieval
from finder_audit import source_photo_upload as upload, source_photo_query_copy_guard as guard

REGISTRY, REG = "registry-after.json", "4b2f20ae8a077a089f5b5a29feef904a8ee51e12d74ad40b00a59bbe192adb6e"
BOXES, BOX = "boxes.json", "cd338456608d95cfeb7e3cdac0ca23abe897496030b6ebf643749760086812e8"
HOLDS, HOLD = "holds.json", "509b2a9a6abfa63fb5885632f51c3e28e5cb798ddf8d2c25eb9cb7ad8aa1732a"
STRIPED = "382aee4b582db0f555cb0dec25fc716c6a1bfdf37d34a4532990842dc0f2f006"
CHEEK = "e7f7d8b4f123b84996e143f8748bd0f90a4995245c01445c7e5cc0d1f17249ba"
LEDGER = "d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4"
CORPUS = "e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0"


def queries(fd):
    for label, name, pin, rect in (
        ("whole", "striped.jpg", STRIPED, None),
        ("crop_mirror", "striped.jpg", STRIPED, (420,350,5712,3800)),
        ("negative", "whitecheek.jpg", CHEEK, None),
    ):
        raw = v._private_read(fd, name, h.MAX_IMAGE_BYTES, "pinned cleared source")
        v._pin(raw, pin, "pinned cleared source")
        im = v._image(raw)
        if rect is not None:
            im = ImageOps.mirror(im.crop(rect))
        im = im.resize((1008, round(im.height*1008/im.width)), Image.Resampling.LANCZOS)
        stream = io.BytesIO()
        im.save(stream, "JPEG", quality=85)
        yield label, stream.getvalue(), im.size


def run(bank, private_parent, knowledge):
    with tempfile.TemporaryDirectory(dir=private_parent) as name:
        root = Path(name)
        with v._root_fd(bank) as src, v._root_fd(root) as dst:
            obj = r.read_input(src, REGISTRY, REG, r.REGISTRY)
            for filename, pin in ((REGISTRY,REG),(BOXES,BOX),(HOLDS,HOLD),
                                  ("striped.jpg",STRIPED),("whitecheek.jpg",CHEEK)):
                raw = v._private_read(src, filename, h.MAX_IMAGE_BYTES, "pinned replay input")
                v._pin(raw, pin, "pinned replay input")
                r.output_file(dst, filename, raw)
            actual, gallery, boxes, _ = retrieval.reviewed_gallery(
                dst, REGISTRY, REG, BOXES, BOX, [REGISTRY,BOXES,HOLDS], HOLDS,HOLD)
            if actual != obj or gallery or boxes or len(obj["rows"]) != 2:
                r.fail("Unexpected isolated registry or gallery")
            direct, linked = r.source_taxon_conflicts(obj["rows"])
            if len(direct) != 1 or linked or not any(row["record_id"] in direct and row["sha256"] == STRIPED
                                                   for row in obj["rows"]):
                r.fail("Unexpected disputed record")
            transformed = list(queries(dst))
            r.output_file(dst, "dummy-config.json", b"config")
            r.output_file(dst, "dummy-weights.bin", b"weights")
            # Only model-runtime preconditions are isolated. The cache has
            # zero gallery entries and is parsed with its actual pin.
            empty_versions = {"replay": "no_encoder_runtime"}
            raw_cache = (h._canonical({**dual.cache.metadata(REG,BOX,empty_versions,HOLD),
                                        "rows":[]})+"\n").encode()
            cache_pin = h._digest(raw_cache)
            r.output_file(dst,"empty-gallery.json",raw_cache)
            results=[]
            for label, raw, size in transformed:
                screen = guard.screen_context(dst, v._image(raw), obj, "hash_geometry",
                                              HOLDS,HOLD,REG,gallery_rows=gallery)
                results.append({"query":label,"sha256":h._digest(raw),"size":list(size),"screen":screen})
            if [row["screen"]["status"] for row in results] != ["review_required","review_required","no_candidates"]:
                r.fail("Unexpected transformed-copy coverage")
        # Dispatch the more difficult fixed crop (not a new observation).
        _, raw, _ = transformed[1]
        pin = h._digest(raw)
        common = dict(query_box=[0,0,1000,1000], copy_guard="hash_geometry",
                      input_bytes=raw, holds_file=HOLDS, holds_pin=HOLD)
        args = (root,REGISTRY,REG,BOXES,BOX,None,pin,"dummy-weights.bin","dummy-config.json")
        dual_args = (*args,"dummy-bio.bin","dummy-bio.json",r.USAGE)
        opts = dict(root=root,registry=REGISTRY,registry_pin=REG,boxes=BOXES,boxes_pin=BOX,
                    holds_file=HOLDS,holds_pin=HOLD,dino_weights="dummy-weights.bin",
                    dino_config="dummy-config.json",bio_weights="dummy-bio.bin",bio_config="dummy-bio.json",
                    knowledge=knowledge,ledger=knowledge/"taxonomy-identities.json",
                    ledger_pin=LEDGER,corpus_pin=CORPUS,usage=r.USAGE)
        def no_network(*args, **kwargs):
            raise AssertionError("Unexpected network")
        with patch.object(socket.socket,"connect",no_network), patch.object(socket.socket,"connect_ex",no_network), \
             patch.object(socket,"create_connection",no_network), \
             patch.object(dual.cache,"pinned_models",return_value=(None,None,None,None)), \
             patch.object(dual.cache,"versions",return_value=empty_versions), \
             patch.object(h,"_validate_backbone_config_bytes"), patch.object(h,"_validate_backbone_weight_bytes"), \
             patch.object(dual.b,"runtime",side_effect=AssertionError("Unexpected BioCLIP runtime")), \
             patch.object(h,"load_backbone_bytes",side_effect=AssertionError("Unexpected DINO runtime")):
            with patch.object(single,"CONFIG_SHA256",h._digest(b"config")):
                dino = single.run(*args,r.USAGE,**common)
            uncached = dual.run(*dual_args,**common)
            cached = dual.run(*dual_args,**common,gallery_cache="empty-gallery.json",gallery_cache_sha256=cache_pin)
            result = upload.run(raw,"unambiguous","lateral","absent",[0,0,1000,1000],query_pin=pin,**opts)
            if cached != uncached or upload.context.nominal_names(uncached) != []:
                r.fail("Dual receipt mismatch")
            if (result["reason"] != "digital_copy_candidate_review_required"
                    or result["documentary_context"]["context_copy_screen_status"] != "review_required"
                    or result["documentary_context"]["candidates"]):
                r.fail("Upload did not withhold documentary candidates")
            for receipt in (dino,uncached,cached,result["query"]):
                if (receipt["reason"] != "digital_copy_candidate_review_required"
                        or receipt["copy_screen"]["status"] != "no_references"
                        or receipt["context_copy_screen"] != results[1]["screen"]
                        or receipt["candidate_reference_assets"] != 0):
                    r.fail("Disputed source copy not blocked")
        return {"schema":"finder-fws-disputed-copy-replay-dev-v1","usage":r.USAGE,
                "registry_sha256":REG,"boxes_sha256":BOX,"holds_sha256":HOLD,
                "fixed_transform_results":results,"nominal_gallery_assets":0,
                "cached_equals_uncached":True,"dino_dual_and_upload_blocked":True,
                "documentary_candidates":0,"encoder_calls":0,
                "model_artifact_preconditions_stubbed":True,"cache_runtime_preconditions_stubbed":True,
                "copy_screen_mocked":False,"training_performed":False,"scientific_validation":False,
                "model_eligible":False,"independence_certified":False}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("bank","private_parent","knowledge"):
        parser.add_argument(key,type=Path)
    opts=parser.parse_args()
    print(json.dumps(run(opts.bank,opts.private_parent,opts.knowledge),indent=2,sort_keys=True))
