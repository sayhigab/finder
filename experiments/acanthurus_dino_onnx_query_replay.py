"""Paired full query replay on already-viewed rights-filtered bank16.
Run separately in installed Torch and ORT-only runtimes. Only aggregate
counts and ordered semantic receipt hash are returned.
"""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
from unittest.mock import patch

from finder_audit import source_photo_query as q, source_photo_dino_onnx as o, source_photo_rights_hold as rights

PLAN = "af14085d13a65633b385d51c188e649b56c47b41e614902b59b06e686fa387e0"
RP = "4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6"
BP = "2705d15eedf2fc406aa9756a7f2e7f854f28eadd2ef69efde0b8410297c3201d"
HP = "31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839"
NAMES = ("registry16.json", "boxes-rights-hold-registry16.json", "rights-hold-registry16.json")
OPTIONAL = ("torch", "torchvision", "transformers", "safetensors", "onnx")


def semantic(receipt, backend):
    result = dict(receipt)
    enc = dict(result["encoder"])
    if backend == "onnx":
        assert enc.pop("backend") == "onnx_fp32_cpu"
        assert enc.pop("graph_sha256") == o.GRAPH_SHA256
        assert enc.pop("required_runtime_version") == o.RUNTIME_VERSION
    else:
        assert "backend" not in enc and "graph_sha256" not in enc
    result["encoder"] = enc
    assert result["status"] == "abstain" and result["confidence"] is None
    assert not any(result[k] for k in ("scientific_validation", "training_performed",
                                       "model_eligible", "independence_certified"))
    assert result["rights_hold_manifest_sha256"] == HP
    assert result["copy_screen"]["mode"] == "hash_geometry"
    return result


def run(root, plan, backend, start=0, stop=28):
    if type(start) is not int or type(stop) is not int or not 0 <= start < stop <= 28:
        raise ValueError("Invalid bounded replay segment")
    if hashlib.sha256(plan.read_bytes()).hexdigest() != PLAN:
        raise ValueError("Frozen plan mismatch")
    optional = {name: importlib.util.find_spec(name) is not None for name in OPTIONAL}
    if backend == "onnx" and any(optional.values()):
        raise ValueError("Run ONNX replay in the ORT-only environment")
    if backend not in ("torch", "onnx"):
        raise ValueError("Invalid replay backend")
    graph = "dino-a.onnx"
    weights, config = ("model.safetensors", "config.json") if backend == "torch" else (None, None)
    extras = [weights, config] if backend == "torch" else [graph]
    with q.v._root_fd(root) as fd:
        obj, rows, boxes, _ = q.s.reviewed_gallery(fd,NAMES[0],RP,NAMES[1],BP,
                                                  [*NAMES,*extras],NAMES[2],HP)
        holdraw=q.v._private_read(fd,NAMES[2],rights.MAX_JSON,"rights hold")
        q.v._pin(holdraw,HP,"rights hold")
        held=rights.read_holds(holdraw,RP,obj["rows"])
    if len(rows)!=14 or sum(r["modality"]=="natural_underwater" for r in rows)!=8 or len(held)!=1:
        raise ValueError("Frozen reference set mismatch")
    mode_counts={}
    receipts=[]
    default = dict(root=root,registry=NAMES[0],registry_pin=RP,boxes_file=NAMES[1],boxes_pin=BP,
                   weights=weights,config=config,usage=q.r.USAGE,top_k=4,copy_guard="hash_geometry",
                   holds_file=NAMES[2],holds_pin=HP,onnx_graph=graph if backend=="onnx" else None)
    cli_baseline=None
    slot_hashes=[]
    for mode_index, mode in enumerate(("whole", "whole_crop")):
        counts=Counter()
        for row_index, row in enumerate(rows):
            slot=mode_index*len(rows)+row_index
            if not start <= slot < stop:
                continue
            result=q.run(**default,query_file=row["file"],query_pin=row["sha256"],
                         query_box=boxes[row["record_id"]] if mode=="whole_crop" else None)
            canonical=semantic(result,backend)
            counts["queries"]+=1
            counts["reason_"+result["reason"]]+=1
            counts["nonempty_nominal_lists"]+=bool(result["candidates"])
            counts["nominal_candidate_entries"]+=len(result["candidates"])
            counts["copy_review_required"]+=result["copy_screen"]["status"]=="review_required"
            counts["context_review_required"]+=result.get("context_copy_screen",{}).get("status")=="review_required"
            counts["supported_targets_sum"]+=result["supported_target_taxa"]
            receipts.append(canonical)
            digest=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
            slot_hashes.append(digest)
            if slot==0: cli_baseline=canonical
            print(f"{backend} replay slot {slot+1}/28",file=sys.stderr,flush=True)
        if counts: mode_counts[mode]=dict(counts)
    # Run CLI and held exact controls only when slot zero is included.
    # Segment hashes and controls are intentionally separable; no individual
    # receipt, source identifier or candidate list is emitted.
    cli_equal=None
    held_blocked=None
    if start==0:
        row=rows[0]
        with q.v._root_fd(root) as fd:
            raw=q.v._private_read(fd,row["file"],q.h.MAX_IMAGE_BYTES,"CLI query")
            q.v._pin(raw,row["sha256"],"CLI query")
        cli=[sys.executable,"-m","finder_audit.source_photo_query","--private-root",str(root),
             "--registry",NAMES[0],"--registry-sha256",RP,"--boxes",NAMES[1],"--boxes-sha256",BP,
             "--holds",NAMES[2],"--holds-sha256",HP,"--usage",q.r.USAGE,"--query-stdin",
             "--query-sha256",row["sha256"],"--top-k","4","--copy-guard","hash_geometry"]
        cli+=["--onnx-graph",graph] if backend=="onnx" else ["--backbone",weights,"--backbone-config",config]
        completed=subprocess.run(cli,input=raw,capture_output=True,check=True)
        if semantic(json.loads(completed.stdout),backend)!=cli_baseline:
            raise ValueError("CLI query receipt differs")
        query=next(row for row in obj["rows"] if row["record_id"] in held)
        with patch.object(q.v,"_image",side_effect=AssertionError("Held query decoded")), \
             patch.object(q.r,"image_info",side_effect=AssertionError("Held query inspected")):
            try:
                q.run(**default,query_file=query["file"],query_pin=query["sha256"])
            except q.h.NasoFieldError as exc:
                if str(exc) != "Query matches a declared held digital identity":
                    raise ValueError("Held query did not reach the pinned rights decision") from None
            else:
                raise ValueError("Held exact query was not blocked")
        cli_equal=True
        held_blocked=True
    if backend=="onnx" and any(name in sys.modules for name in OPTIONAL):
        raise ValueError("Heavy runtime imported during ONNX replay")
    payload=json.dumps(receipts,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return {"schema":"finder-source-photo-onnx-query-replay-v1","backend":backend,
            "plan_sha256":PLAN,"registry_sha256":RP,"boxes_sha256":BP,"holds_sha256":HP,
            "query_originals":len(rows),"query_calls":len(receipts),
            "segment_start":start,"segment_stop":stop,
            "semantic_receipt_sha256":hashlib.sha256(payload).hexdigest(),
            "ordered_slot_sha256":slot_hashes,
            "modes":mode_counts,"actual_cli_equal":cli_equal,"held_exact_blocked_before_decode":held_blocked,
            "absent_optional_modules":sorted(name for name,in_env in optional.items() if not in_env),
            "scientific_validation":False,"independence_certified":False,"training_performed":False,
            "model_eligible":False}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("plan",type=Path)
    parser.add_argument("backend",choices=["torch","onnx"])
    parser.add_argument("--start",type=int,default=0)
    parser.add_argument("--stop",type=int,default=28)
    args=parser.parse_args()
    stamp=time.perf_counter()
    print(json.dumps(run(args.root,args.plan,args.backend,args.start,args.stop),sort_keys=True,indent=2,allow_nan=False))
    print(f"Total seconds: {time.perf_counter()-stamp:.3f}",file=sys.stderr)
