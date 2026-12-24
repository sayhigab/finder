"""Offline geometry comparison on two pinned Camtrap DP metadata sources."""
import argparse
from collections import Counter
import csv
from decimal import Decimal, InvalidOperation, localcontext
import hashlib
import json
import math
from pathlib import Path

from finder_audit.camtrap_dp import audit_camtrap_dp
from finder_audit.normalized_box import BOX, normalized_box

PINS = {
    "tdwg": {
        "datapackage.json": "f619c8311796a0a26b6d46f911c9a4a8a17bf30e4f97485f6bc4fe91296139ab",
        "deployments.csv": "96084baa2eaac9221780ebd0fc096c23a1317b354931b71be0335280e4bcec7b",
        "media.csv": "910596bb60af429fc955f17401ce98b915e9c8e72e491c1e715f3b51cfc6bbce",
        "observations.csv": "845cfb09da01f3e60139b1c5b31088318ff17b7f4bafcc913bd7cd63f01289ca",
    },
    "gbif": {
        "datapackage.json": "c1dac52cd385e345edec9a8604fb4c1b0d9637c72caccc70343577bf97c00c12",
        "deployments.csv": "7a00accdfdaf66428610f29fb5f0862e93ac040767b8d8f432d13b0e84ba540b",
        "media.csv": "8a1872b6a1c850a39226b16c6d825514083505fc942f06d08a13afd6a947d45a",
        "observations.csv": "c7e3366f13b4b88ca293682b435b9688d790e779efb67a23f30fc55a6feb1a50",
    },
}


def legacy(v):
    if not any(v):
        return "missing"
    if not all(v):
        return "partial"
    try:
        x,y,w,h=map(float,v)
    except ValueError:
        return "invalid"
    return ("valid" if all(map(math.isfinite,(x,y,w,h))) and min(x,y)>=0 and min(w,h)>0
            and max(x,y,w,h)<=1 and x+w<=1+1e-9 and y+h<=1+1e-9 else "invalid")


def reference(v):
    # Independent high-precision Decimal sums, not Fraction or Finder's parser.
    if not any(v):
        return "missing"
    if not all(v):
        return "partial"
    if any(len(t)>256 for t in v):
        return "unsupported_precision"
    if any(not set(t)<=set("0123456789+-.eE") for t in v):
        return "invalid_numeric"
    try:
        d=[Decimal(t) for t in v]
    except InvalidOperation:
        return "invalid_numeric"
    if not all(t.is_finite() for t in d):
        return "invalid_numeric"
    if any(len(t.as_tuple().digits)>64 or abs(t.as_tuple().exponent)>128 for t in d):
        return "unsupported_precision"
    with localcontext() as context:
        context.prec=512
        x,y,w,h=d
        if w<=0 or h<=0:
            return "nonpositive_extent"
        if x<0 or y<0 or x+w>1 or y+h>1:
            return "out_of_bounds"
    return "valid"


def check(source, profile):
    for name,digest in PINS[profile].items():
        if hashlib.sha256((source/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Pinned metadata differs")
    report=audit_camtrap_dp(source/"datapackage.json")
    states,old,transitions,axes=Counter(),Counter(),Counter(),Counter()
    excess=[]
    missing={"","NA","NaN","nan"} if profile=="tdwg" else {""}
    with (source/"observations.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            vals=[row[k].strip() for k in BOX]
            vals=["" if v in missing else v for v in vals]
            prior=legacy(vals)
            state=reference(vals)
            actual=normalized_box(dict(zip(BOX,vals)))[0]
            if actual!=state:
                raise ValueError("Independent decimal reference disagrees")
            old[prior]+=1;states[state]+=1
            coarse=state if state in ("missing","partial","valid") else "invalid"
            if prior!=coarse:
                transitions[f"{prior}_to_{state}"]+=1
                if prior=="valid" and state=="out_of_bounds":
                    with localcontext() as context:
                        context.prec=512
                        x,y,w,h=map(Decimal,vals)
                        excess.append(max(x+w-1,y+h-1))
                        axes["right"]+=x+w>1
                        axes["bottom"]+=y+h>1
    if any(states[k]!=v for k,v in report["box_validation_details"].items()):
        raise ValueError("Preflight and independent aggregate disagree")
    if sum(states.values())!=report["counts"]["observations"]:
        raise ValueError("Row count differs")
    return {"profile":profile,"observations":sum(states.values()),"legacy_box_rows":dict(old),
            "exact_box_rows":report["box_rows"],"exact_details":report["box_validation_details"],
            "classification_transitions":dict(transitions),
            "former_valid_overrun":({"minimum":str(min(excess)),"maximum":str(max(excess)),
                                     "axis_counts":dict(axes)} if excess else None),
            "eligible_candidates":report["image_readiness"]["public_single_animal_box_event_candidates"]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tdwg",required=True,type=Path)
    p.add_argument("--gbif",required=True,type=Path)
    args=p.parse_args()
    print(json.dumps([check(args.tdwg,"tdwg"),check(args.gbif,"gbif")],indent=2))
