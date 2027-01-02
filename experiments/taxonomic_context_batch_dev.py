"""Replay three offline documentary lookup strategies against the pinned previous revision."""
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import types
from unittest.mock import patch

from finder_audit import taxonomic_context as current
from finder_audit import source_photo_candidate_context as candidate

BASE = "151fbdb847001cd5b51fb41dc50484f13c3ed962"
BASE_FILES = {
    "taxonomic_context": "221c5b4893a53a3d7d33618b2159c9ce26637cc06fc61fb0a25ec0afaba6766a",
    "source_photo_candidate_context": "86a3e7fc096712f73e62d0d9239a07b868d38321df694cf92cc779a90d38b634",
}
LEDGER = "d7da1c47df8441a1d2bfa32c9b74db440af3a4d9070d797f8a73f930694c92a4"
CORPUS = "e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0"
BASE_RESPONSE = "31d2da08aa01b562f9b0fdfde48d37d379ea003215f96e9a460fe32c12172013"
BASE_CANDIDATE = "21a46ff963bfa50f431542f6bc79ef873e3fdf28000850ae239da7739d25301d"
TARGETS = (159578, 159580, 159581, 301914, 126750)
ROOT = Path(__file__).resolve().parents[1]


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()


def old_module(name):
    # The local historical project source is fixed to exact known bytes.
    raw = subprocess.check_output(["git", "show", BASE+":src/finder_audit/"+name+".py"],
                                  cwd=ROOT, timeout=15)
    if hashlib.sha256(raw).hexdigest() != BASE_FILES[name]:
        raise ValueError("Historical source pin mismatch")
    module = types.ModuleType("finder_audit._baseline_"+name)
    module.__package__ = "finder_audit"
    exec(compile(raw, name+".py", "exec"), module.__dict__)
    return module


def run():
    old = old_module("taxonomic_context")
    old_candidate = old_module("source_photo_candidate_context")
    old_candidate.c = old
    k = ROOT/"docs/fish-keys/knowledge"
    l = k/"taxonomy-identities.json"

    def serial():
        return [old.query(k,l,LEDGER,i,limit=200,offset=0) for i in TARGETS]
    ledger = current._ledger_many

    def repeated(path, digest, targets):
        # Diagnostic comparison only: load the *same pinned* ledger separately
        # for every taxon while still sharing one corpus scan.
        p, n = {}, {}
        for target in targets:
            a, i, b = ledger(path,digest,(target,))
            p.update(a)
            n.update(b)
        return p, i, n

    def batched_repeated_ledger():
        with patch.object(current,"_ledger_many",side_effect=repeated):
            pages = current.query_many(k,l,LEDGER,TARGETS,limit=200,offset=0)
        return [pages[i] for i in TARGETS]

    def batched():
        pages = current.query_many(k,l,LEDGER,TARGETS,limit=200,offset=0)
        return [pages[i] for i in TARGETS]

    methods = {"serial_original":serial,"batch_repeated_ledger":batched_repeated_ledger,
               "batch_single_ledger":batched}
    order = list(methods)
    times = {name:[] for name in order}
    for j in range(3):
        for name in order[j:]+order[:j]:
            start = time.perf_counter()
            out = methods[name]()
            duration = time.perf_counter()-start
            if (hashlib.sha256(encode(out)).hexdigest()!=BASE_RESPONSE
                    or any(x["corpus"]["ordered_names_and_bytes_sha256"]!=CORPUS for x in out)):
                raise ValueError("Response or corpus differs from known pinned baseline")
            times[name].append(round(duration,6))

    # A synthetic receipt, not model output, using the existing test fixture.
    sys.path.insert(0,str(ROOT/"tests"))
    try:
        from test_source_photo_candidate_context import dual
        raw = encode(dual())
    finally:
        sys.path.pop(0)
    pin = hashlib.sha256(raw).hexdigest()
    before = old_candidate.from_receipt_bytes(raw,pin,k,l,LEDGER,CORPUS)
    after = candidate.from_receipt_bytes(raw,pin,k,l,LEDGER,CORPUS)
    if encode(before)!=encode(after) or hashlib.sha256(encode(after)).hexdigest()!=BASE_CANDIDATE:
        raise ValueError("Candidate-context output changed")
    return {"schema":"finder-context-batch-dev-v1","base_commit":BASE,
        "ledger_sha256":LEDGER,"corpus_sha256":CORPUS,
        "files":out[0]["corpus"]["files_scanned"],"facts":out[0]["corpus"]["rows_scanned"],
        "target_nominal_counts":dict(zip(map(str,TARGETS),[x["pagination"]["total_matches"] for x in out])),
        "target_count":len(TARGETS),"same_bytes_all_methods":True,
        "baseline_response_sha256":BASE_RESPONSE,"candidate_context_fixture_same_bytes":True,
        "candidate_context_fixture_count":len(after["candidates"]),
        "candidate_context_fixture_sha256":BASE_CANDIDATE,"runs_seconds":times,
        "medians_seconds":{n:round(statistics.median(t),6) for n,t in times.items()},
        "scientific_validation":False,"training_performed":False,"model_eligible":False}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2,sort_keys=True))
