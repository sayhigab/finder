"""Bind explicit private visual decisions to the fixed preflight and pair queue."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from finder_audit.provenance import stable_digest
from mountain_zebra_pilot_media import SELECTION, locked, path

EVENT_STATES={"unreviewed","no_recognizable_person","recognizable_person","uncertain"}
PAIR_STATES={"unreviewed","distinct_visible_content","potential_duplicate","uncertain"}


def validate_review(preflight,pairs,review,digest):
    if (preflight.get("selection_sha256")!=SELECTION
            or preflight.get("status")!="private_visual_review_required"
            or preflight.get("cross_event_exact_duplicate_groups")!=0
            or preflight.get("events")!=263
            or preflight.get("cross_train_test_candidates_union")!=len(pairs)
            or preflight.get("candidate_digest")!=stable_digest(pairs)
            or review.get("preflight_sha256")!=digest
            or review.get("candidate_digest")!=stable_digest(pairs)):
        raise ValueError("Missing, changed or stopped media preflight")
    events,decisions=review.get("event_decisions"),review.get("candidate_decisions")
    if (not isinstance(events,list) or len(events)!=preflight["events"] or any(x not in EVENT_STATES for x in events)
            or not isinstance(decisions,list) or len(decisions)!=len(pairs) or any(x not in PAIR_STATES for x in decisions)):
        raise ValueError("Invalid review decision list")
    if any(x!="no_recognizable_person" for x in events) or any(x!="distinct_visible_content" for x in decisions):
        raise ValueError("Unresolved event screening or potential crossing duplicate")
    return {"event_screening":dict(Counter(events)),"candidate_review":dict(Counter(decisions)),
            "candidate_digest":stable_digest(pairs),"review_sha256":stable_digest(review),
            "limitation":"Distinct visible content does not establish independent animals or absence of leakage."}


def inputs(directory):
    raw=(directory/"preflight.json").read_bytes()
    preflight=json.loads(raw)
    pairs=json.loads((directory/"private-pairs.json").read_text())
    return preflight,pairs,hashlib.sha256(raw).hexdigest()


def template(directory):
    selected=locked(directory)
    preflight,pairs,digest=inputs(directory)
    if (preflight.get("selection_sha256")!=SELECTION or preflight.get("status")!="private_visual_review_required"
            or preflight.get("candidate_digest")!=stable_digest(pairs) or preflight.get("events")!=len(selected)
            or preflight.get("cross_event_exact_duplicate_groups")!=0):
        raise ValueError("Stopped or changed preflight")
    review={"preflight_sha256":digest,"candidate_digest":stable_digest(pairs),
            "event_decisions":["unreviewed"]*len(selected),"candidate_decisions":["unreviewed"]*len(pairs)}
    with (directory/"review.json").open("x",encoding="utf-8") as f:
        json.dump(review,f,indent=2);f.write("\n")
    print("Blank local review template; no decisions inferred.")


def gate(directory):
    selected=locked(directory)
    preflight,pairs,digest=inputs(directory)
    review=json.loads((directory/"review.json").read_text())
    aggregate=validate_review(preflight,pairs,review,digest)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    if len(hashes)!=preflight["frames"] or stable_digest(hashes)!=preflight["ordered_byte_hash_digest"]:
        raise ValueError("Ordered byte hashes changed")
    index=0
    for i,e in enumerate(selected):
        for j,_ in enumerate(e["frames"]):
            if hashlib.sha256(path(directory,i,j).read_bytes()).hexdigest()!=hashes[index]:
                raise ValueError("Local bytes changed after review")
            index+=1
    return aggregate


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("template","gate"))
    p.add_argument("--directory",required=True,type=Path)
    a=p.parse_args()
    if a.stage=="template":
        template(a.directory)
    else:
        print(json.dumps(gate(a.directory),indent=2))
