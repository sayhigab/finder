"""Real local upload/dual/documentary integration on pinned prior development photos.

No new label, scientific score, training, independent sample, or held image use.
The real operator declarations are replayed from the existing frozen box manifest.
"""
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import socket
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

from PIL import ImageOps
from experiments import acanthurus_historical_satellite_compare as wave
from finder_audit import source_photo_candidate_context as context
from finder_audit import source_photo_query as q
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as retrieval
from finder_audit import source_photo_rights_hold as rights
from finder_audit import source_photo_upload as upload
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v

REGISTRY = "registry16.json"
BOXES = "boxes-rights-hold-registry16.json"
HOLDS = "rights-hold-registry16.json"
LEDGER_PIN = "d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4"
CORPUS_PIN = "fb4479abca13b09b791bbb930df0fc105c8a6367be47b757fb9ab2b123994e1b"


def no_network(*args, **kwargs):
    raise RuntimeError("Network is forbidden during offline development replay")


def truth(root, knowledge, ledger):
    ancillary = [REGISTRY, BOXES, HOLDS, "dino.safetensors", "dino-config.json", "bioclip.bin", "bioclip-config.json"]
    with v._root_fd(root) as fd:
        registry = r.read_input(fd, REGISTRY, wave.REG, r.REGISTRY)
        hold_raw = v._private_read(fd, HOLDS, rights.MAX_JSON, "rights hold")
        v._pin(hold_raw, wave.HOLD, "rights hold")
        held = rights.read_holds(hold_raw, wave.REG, registry["rows"])
        linked = rights.linked_digital_tokens(registry["rows"], held)
        forbidden = {x["sha256"] for x in registry["rows"] if x["record_id"] in linked}
        if len(registry["rows"]) != 85 or len(held) != 1 or not forbidden:
            r.fail("Unexpected frozen rights declarations")
        box_raw = v._private_read(fd, BOXES, q.d.MAX_MANIFEST, "reviewed focal boxes")
        v._pin(box_raw, wave.BOX, "reviewed focal boxes")
        readings = {x["record_id"]: x["readings"][0] for x in json.loads(box_raw)["rows"]}
    # Instrument the actual visual boundaries, not the model or its outputs.
    # Hashing held bytes is allowed for archive integrity; no Pillow call
    # (including mere format verification) may see a held digest.
    scans = Counter()
    original_info, original_image = r.image_info, v._image
    def guarded_info(raw):
        scans["format_checks"] += 1
        if h._digest(raw) in forbidden:
            scans["held_format_attempts"] += 1
            raise AssertionError("Held source inspected")
        return original_info(raw)
    def guarded_image(raw, *args, **kwargs):
        scans["pixel_decodes"] += 1
        if h._digest(raw) in forbidden:
            scans["held_decode_attempts"] += 1
            raise AssertionError("Held source decoded")
        return original_image(raw, *args, **kwargs)
    with patch.object(r,"image_info",side_effect=guarded_info), patch.object(v,"_image",side_effect=guarded_image), \
            patch.object(socket.socket,"connect",no_network), patch.object(socket.socket,"connect_ex",no_network), \
            patch.object(socket,"create_connection",no_network):
        with v._root_fd(root) as fd:
            obj,gallery,boxes,_=retrieval.reviewed_gallery(
                fd,REGISTRY,wave.REG,BOXES,wave.BOX,ancillary,HOLDS,wave.HOLD)
            if len(gallery)!=14 or set(boxes)&linked:
                r.fail("Frozen reviewed source roster changed")
            # Freeze selection only on prior provenance, declared geometry and
            # support. No embedding, copy screen or correctness outcome is used.
            selected=None
            for row in sorted(gallery,key=lambda x:(x["sha256"],x["record_id"])):
                filtered,origin=q.filter_gallery(obj["rows"],gallery,row["sha256"])
                _,targets,controls=q.supported_gallery(filtered,obj["rows"])
                if targets>=q.MIN_TARGET_LABELS and controls and origin=="known_bytes_source_groups_excluded":
                    selected=row
                    break
            if selected is None:
                r.fail("No supported previously viewed focal query")
            raw=v._private_read(fd,selected["file"],h.MAX_IMAGE_BYTES,"prior development query")
            v._pin(raw,selected["sha256"],"prior development query")
            source_box=boxes[selected["record_id"]]
            source_read=readings[selected["record_id"]]
            x0,y0,x1,y1=source_box
            mirror_buffer=io.BytesIO()
            ImageOps.mirror(v._image(raw)).save(mirror_buffer,format="PNG")
            mirror=mirror_buffer.getvalue()
            if h._digest(mirror)==selected["sha256"]:
                r.fail("Expected a transformed digital copy")
        before=set(root.iterdir())
        results={}
        common=["--private-root",str(root),"--registry",REGISTRY,"--registry-sha256",wave.REG,
                "--boxes",BOXES,"--boxes-sha256",wave.BOX,"--holds",HOLDS,"--holds-sha256",wave.HOLD,
                "--dino-weights","dino.safetensors","--dino-config","dino-config.json",
                "--bioclip-weights","bioclip.bin","--bioclip-config","bioclip-config.json",
                "--knowledge",str(knowledge),"--species-ledger",str(ledger),"--ledger-sha256",LEDGER_PIN,
                "--corpus-sha256",CORPUS_PIN,"--usage",r.USAGE,
                "--focal",source_read["focal"],"--pose",source_read["pose"],
                "--marker","present" if source_read["visible_label_or_marker"] else "absent"]
        cases=(("prior_reviewed_focal",raw,source_box),
               ("mirrored_same_gallery_photo",mirror,(1000-x1,y0,1000-x0,y1)))
        for tag,content,box in cases:
            args=common+["--query-box",*map(str,box),"--query-sha256",h._digest(content)]
            stream=SimpleNamespace(buffer=io.BytesIO(content),isatty=lambda:False)
            stdout,stderr=io.StringIO(),io.StringIO()
            started=time.perf_counter()
            with patch.object(sys,"stdin",stream),redirect_stdout(stdout),redirect_stderr(stderr):
                status=upload.main(args)
            seconds=round(time.perf_counter()-started,3)
            if status!=0:
                r.fail("Real local upload command blocked")
            result=json.loads(stdout.getvalue())
            query=result["query"]; documentary=result["documentary_context"]
            if (result["status"]!="abstain" or result["confidence"] is not None
                    or result["identified_taxon"] is not None or result["supported_taxonomic_rank"] is not None
                    or not result["intake"]["declared_rights_hold_checked"]
                    or result["intake"]["rights_hold_manifest_sha256"]!=wave.HOLD
                    or result["intake"]["fish_presence_verified"] is not False
                    or result["intake"]["focal_identity_verified"] is not False
                    or query["copy_screen"]["mode"]!="hash_geometry"
                    or query["scientific_validation"] is not False
                    or documentary["dual_query_reason"]!=query["reason"]
                    or set(root.iterdir())!=before):
                r.fail("Unexpected real integrated upload outcome")
            names=context.nominal_names(query)
            evidence=[character for candidate in documentary["candidates"] for character in candidate["characters"]]
            if ([x["taxon_name"] for x in documentary["candidates"]]!=names
                    or any(x["observed_in_query_photo"] is not None for x in evidence)):
                r.fail("Documentary evidence unexpectedly changed")
            if tag=="mirrored_same_gallery_photo" and (names or query["reason"]!="digital_copy_candidate_review_required"):
                r.fail("Digital copy must withhold nominal and documentary candidates")
            results[tag]={"status":result["status"],"reason":query["reason"],
                          "origin":query["origin"],"intake_status":result["intake"]["status"],
                          "candidate_count":len(names),"dual_lists_nonempty":all(query["candidates"].values()),
                          "gallery_references_after_filters":query["candidate_reference_assets"],
                          "copy_screen":query["copy_screen"],"documentary_character_slots":len(evidence),
                          "documentary_source_statements":sum(len(x["records"]) for x in evidence),
                          "observed_characters":0,"wrote_query_or_receipt":False,"seconds":seconds}
        if scans["held_format_attempts"] or scans["held_decode_attempts"]:
            r.fail("Rights hold inspection violation")
    return {"usage":r.USAGE,"selection":"first_sha_reviewed_focal_with_two_supported_targets_and_control_then_its_mirror",
            "registry_sha256":wave.REG,"boxes_sha256":wave.BOX,"hold_manifest_sha256":wave.HOLD,
            "held_digital_assets":len(forbidden),"held_format_attempts":0,"held_decode_attempts":0,
            "nonheld_format_checks":scans["format_checks"],"nonheld_pixel_decodes":scans["pixel_decodes"],
            "results":results,"model_eligible":False,"training_performed":False,"scientific_validation":False,
            "independence_certified":False,"confidence":None}


if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("Usage: python -m experiments.source_photo_upload_real_smoke BANK KNOWLEDGE LEDGER")
    try:
        out=truth(*map(Path,sys.argv[1:]))
    except (h.NasoFieldError,ValueError,OSError,RuntimeError,KeyError,TypeError,AssertionError,ImportError):
        raise SystemExit("Private real upload replay blocked") from None
    print(json.dumps(out,sort_keys=True,indent=2))
