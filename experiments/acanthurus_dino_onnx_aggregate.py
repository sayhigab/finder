"""Aggregate contiguous query checkpoint receipts without releasing slot hashes."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re

from acanthurus_dino_onnx_query_replay import PLAN, RP, BP, HP, OPTIONAL
from finder_audit import source_photo_dino_onnx as encoder

def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def aggregate(root):
    results={}
    for backend in ("torch","onnx"):
        hashes=[];counts=defaultdict(Counter);segment_hashes=[]
        for start in range(0,28,4):
            stop=start+4
            t=json.loads((root/f"{backend}-{start}-{stop}.json").read_text())
            if (t["backend"]!=backend or t["segment_start"]!=start or t["segment_stop"]!=stop
                or t["query_calls"]!=4 or len(t["ordered_slot_sha256"])!=4 or t["query_originals"]!=14
                or (t["plan_sha256"],t["registry_sha256"],t["boxes_sha256"],t["holds_sha256"])!=(PLAN,RP,BP,HP)
                or any(t[k] is not False for k in ("scientific_validation","independence_certified","training_performed","model_eligible"))):
                raise ValueError("Invalid segment contract")
            if any(not re.fullmatch(r"[0-9a-f]{64}",x) for x in (*t["ordered_slot_sha256"],t["semantic_receipt_sha256"])):
                raise ValueError("Invalid digest")
            flags=(t["actual_cli_equal"],t["held_exact_blocked_before_decode"])
            if flags!=((True,True) if start==0 else (None,None)):
                raise ValueError("Invalid control checkpoint")
            if backend=="onnx" and t["absent_optional_modules"]!=sorted(OPTIONAL):
                raise ValueError("Heavy runtime not absent")
            hashes.extend(t["ordered_slot_sha256"]);segment_hashes.append(t["semantic_receipt_sha256"])
            for mode,c in t["modes"].items():counts[mode].update(c)
        results[backend]={"hashes":hashes,"counts":{k:dict(v) for k,v in counts.items()},
                          "segment_hashes":segment_hashes}
    if results["torch"]!=results["onnx"]:
        raise ValueError("Paired replay differs")
    r=results["torch"]
    if set(r["counts"])!={"whole","whole_crop"} or any(c["queries"]!=14 for c in r["counts"].values()):
        raise ValueError("Unexpected mode coverage")
    return {"schema":"finder-acanthurus-dino-onnx-full-query-dev-v1","plan_sha256":PLAN,
            "paired_originals":14,"paired_query_calls":28,"matched_semantic_receipts":28,"segments":7,
            "ordered_semantic_receipt_digest_list_sha256":sha(r["hashes"]),
            "mode_aggregate_per_backend":r["counts"],"actual_cli_equal_both":True,
            "held_exact_blocked_before_decode_both":True,"onnx_only_absent_optional_modules":sorted(OPTIONAL),
            "graph_sha256":encoder.GRAPH_SHA256,"status":"abstain_only","confidence":None,
            "scientific_validation":False,"training_performed":False,
            "independence_certified":False,"model_eligible":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("root",type=Path)
    args=p.parse_args()
    print(json.dumps(aggregate(args.root),sort_keys=True,indent=2,allow_nan=False))
