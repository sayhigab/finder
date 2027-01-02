"""Offline actual ONNX upload CLI on frozen development sources, not accuracy."""
import argparse
from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import sys
from types import SimpleNamespace
from unittest.mock import patch

from finder_audit import source_photo_upload as u
from finder_audit import source_photo_rights_hold as rights
from finder_audit import source_photo_dino_onnx as o
from finder_audit import source_photo_candidate_context as context
from experiments import acanthurus_dino_onnx_query_replay as wave

LEDGER = "d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4"
CORPUS = "e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0"
PLAN = "all_fourteen_frozen_gallery_rows_in_existing_order_then_exact_hold_and_environment_block"
HEAVY = ("torch", "torchvision", "transformers", "safetensors", "open_clip")


def run(root, knowledge, ledger):
    if any(importlib.util.find_spec(x) is not None for x in HEAVY):
        raise ValueError("Run without heavyweight encoder packages")
    if context.ONNX_ENCODER != {"name":u.h.BACKBONE,"revision":u.h.BACKBONE_REVISION,
        "weights_sha256":u.h.BACKBONE_SHA256,"config_sha256":u.q.CONFIG_SHA256,
        "backend":"onnx_fp32_cpu","graph_sha256":o.GRAPH_SHA256,
        "required_runtime_version":o.RUNTIME_VERSION}:
        raise ValueError("Producer and reader encoder pins differ")
    reg, boxesfile, hold = wave.NAMES
    counts = Counter()
    original_decode, original_info = u.v._image, u.r.image_info
    with u.v._root_fd(root) as fd:
        registry = u.r.read_input(fd,reg,wave.RP,u.r.REGISTRY)
        held = rights.read_holds(u.v._private_read(fd,hold,rights.MAX_JSON,"hold"),wave.RP,registry["rows"])
        forbidden = {row["sha256"] for row in registry["rows"]
                     if row["record_id"] in rights.linked_digital_tokens(registry["rows"],held)}
        assert len(held)==1 and forbidden
        boxraw=u.v._private_read(fd,boxesfile,u.q.d.MAX_MANIFEST,"frozen box declarations")
        u.v._pin(boxraw,wave.BP,"boxes")
        declarations={row["record_id"]:row["readings"][0] for row in json.loads(boxraw)["rows"]}
    def guarded(func):
        def call(raw,*args,**kwargs):
            if u.h._digest(raw) in forbidden:
                raise AssertionError("Held bytes reached image inspection")
            return func(raw,*args,**kwargs)
        return call
    def no_network(*args,**kwargs):
        raise AssertionError("Unexpected network access")
    flags=["--private-root",str(root),"--registry",reg,"--registry-sha256",wave.RP,
           "--boxes",boxesfile,"--boxes-sha256",wave.BP,"--holds",hold,"--holds-sha256",wave.HP,
           "--onnx-graph","dino-a.onnx","--knowledge",str(knowledge),"--species-ledger",str(ledger),
           "--ledger-sha256",LEDGER,"--corpus-sha256",CORPUS,"--usage",u.r.USAGE,"--top-k","4"]
    outputs=[]
    before=set(root.iterdir())
    def cli(raw, extra, expected=0):
        stdout, stderr=io.StringIO(),io.StringIO()
        with patch.object(sys,"stdin",SimpleNamespace(isatty=lambda:False,buffer=io.BytesIO(raw))), \
             redirect_stdout(stdout),redirect_stderr(stderr):
            code=u.main(flags+extra)
        if code!=expected: raise ValueError("Unexpected real upload exit")
        if expected:
            assert stdout.getvalue()==""
            return None
        result=json.loads(stdout.getvalue())
        assert result["schema"]==u.ONNX_SCHEMA and result["status"]=="abstain"
        assert result["identified_taxon"] is None and result["confidence"] is None
        assert all(result[x] is False for x in ("scientific_validation","training_performed","model_eligible","independence_certified"))
        return result
    with patch.object(u.v,"_image",side_effect=guarded(original_decode)), \
         patch.object(u.r,"image_info",side_effect=guarded(original_info)), \
         patch.object(socket.socket,"connect",no_network),patch.object(socket.socket,"connect_ex",no_network), \
         patch.object(socket,"create_connection",no_network):
        with u.v._root_fd(root) as fd:
            obj,rows,boxes,_=u.q.s.reviewed_gallery(fd,reg,wave.RP,boxesfile,wave.BP,
              [*wave.NAMES,"dino-a.onnx"],hold,wave.HP)
            assert len(rows)==14 and len(obj["rows"])==85
            for row in rows:
                raw=u.v._private_read(fd,row["file"],u.h.MAX_IMAGE_BYTES,"previously reviewed development original")
                dec=declarations[row["record_id"]]
                extra=["--focal",dec["focal"],"--pose",dec["pose"],"--marker",
                       "present" if dec["visible_label_or_marker"] else "absent",
                       "--query-box",*map(str,boxes[row["record_id"]]),"--query-sha256",row["sha256"]]
                result=cli(raw,extra)
                query=result["query"];doc=result["documentary_context"]
                counts["actual_cli_queries"]+=1
                if query is None:
                    assert doc is None and result["reason"]=="source_scene_focal_unclear_or_contextual"
                    counts["intake_context_blocked"]+=1
                    outputs.append(result)
                    continue
                assert doc is not None and query["encoder"]==context.ONNX_ENCODER
                assert "agreement" not in query and doc["schema"]=="finder-source-photo-candidate-context-onnx-v1"
                assert doc["onnx_query_sha256"]==hashlib.sha256(
                    (json.dumps(query,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()).hexdigest()
                assert {x["taxon_name"] for x in query["candidates"]}=={x["taxon_name"] for x in doc["candidates"]}
                assert not any(c["observed_in_query_photo"] is not None for x in doc["candidates"] for c in x["characters"])
                counts["encoder_path_receipts"]+=1
                counts["nominal_lists"]+=bool(query["candidates"])
                counts["candidate_entries"]+=len(query["candidates"])
                counts["copy_blocked"]+=query["reason"]=="digital_copy_candidate_review_required"
                outputs.append(result)
            heldrow=next(row for row in obj["rows"] if row["record_id"] in held)
            raw=u.v._private_read(fd,heldrow["file"],u.h.MAX_IMAGE_BYTES,"held digest control only")
            cli(raw,["--focal","unambiguous","--pose","lateral","--marker","absent",
                     "--query-box","0","0","1000","1000"],2)
        out=cli(b"unopened bytes",["--field-environment","surface_uncertain","--focal","unambiguous",
               "--pose","lateral","--marker","absent","--query-box","0","0","1000","1000"])
        assert out["query"] is None and out["documentary_context"] is None
    assert before==set(root.iterdir()) and not any(x in sys.modules for x in (*HEAVY,"onnx"))
    return {"schema":"finder-onnx-upload-real-development-replay-v1","plan":PLAN,
            "registry_sha256":wave.RP,"boxes_sha256":wave.BP,"holds_sha256":wave.HP,
            "corpus_sha256":CORPUS,"ledger_sha256":LEDGER,"graph_sha256":o.GRAPH_SHA256,
            "runtime_version":o.RUNTIME_VERSION,"counts":dict(counts),
            "held_exact_blocked_before_decode":True,"environment_block_without_query":True,
            "heavyweight_packages_absent":list(HEAVY),"onnx_package_not_imported":True,
            "no_intermediate_files":True,"training_performed":False,"scientific_validation":False,
            "independence_certified":False,"model_eligible":False,
            "ordered_receipt_sha256":hashlib.sha256(json.dumps(outputs,sort_keys=True,
              separators=(",",":"),allow_nan=False).encode()).hexdigest()}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","knowledge","ledger"): parser.add_argument(name,type=Path)
    a=parser.parse_args()
    print(json.dumps(run(a.root,a.knowledge,a.ledger),sort_keys=True,indent=2,allow_nan=False))
