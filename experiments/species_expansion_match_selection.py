"""Select supplemental matching-side events using a pinned visual review."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

from species_expansion_selection import old_manifests, encoded, IDENTITY
from species_expansion_media import load_selection, PIN
from species_pilot_selection import KNOWN, eligible_rows, digest
from species_gate_selection import OTHER

SEED="finder-expansion-matched-v2"
REVIEW_SHA="b432671c64464770e0053b90e8cbcfdef287f2b9f634934ebb0d05aba7abba38"
VISIBLE="visible_annotated_animal_no_person"
BLANK="visible_empty_no_person"


def rank(*fields):
    return hashlib.sha256(json.dumps([SEED,*fields],separators=(",",":")).encode()).hexdigest()


def choose_matches(eligible, prior, rows, decisions):
    if len(rows)!=len(decisions):
        raise ValueError("Review length mismatch")
    positives={r["location"] for r,d in zip(rows,decisions) if d==VISIBLE}
    blanks={r["location"] for r,d in zip(rows,decisions) if d==BLANK}
    candidate_locations={r["location"] for r in rows if r["label"]=="empty"}
    missing_blank=(positives-blanks)&candidate_locations
    missing_animal=(blanks-positives)&candidate_locations
    excluded={f:{r[f] for r in prior+rows} for f in IDENTITY}
    events={}
    for label in (*KNOWN,"empty"):
        for r in eligible.get(("train",label),[]):
            loc=r["location"]
            if (r["split"]!="train" or r["label"]!=label
                or loc not in (missing_blank if label=="empty" else missing_animal)
                or any(r[f] in excluded[f] for f in IDENTITY)):
                continue
            seq=r["sequence"]
            if seq not in events or rank("frame",r["image_id"])<rank("frame",events[seq]["image_id"]):
                events[seq]=r
    selected=[]
    counts=Counter()
    for r in sorted(events.values(),key=lambda r:rank("event",r["sequence"])):
        loc=r["location"]
        if counts[loc]<2:
            selected.append(r)
            counts[loc]+=1
    if any(len({r[f] for r in selected})!=len(selected) for f in IDENTITY):
        raise ValueError("Duplicate selected identity")
    return selected,{"initial_matched_camera_groups":len(positives&blanks),
        "missing_blank_camera_groups":len(missing_blank),"missing_animal_camera_groups":len(missing_animal),
        "selected_camera_groups":len(counts),"selected_counts":dict(Counter(r["label"] for r in selected))}


def select(metadata,selection,review_file,output):
    rows=load_selection(selection)
    if digest(review_file)!=REVIEW_SHA:
        raise ValueError("Historical expansion review changed")
    review=json.loads(review_file.read_text())
    if review["selection_sha256"]!=PIN or review["completed_before_predictions"] is not True:
        raise ValueError("Unverified expansion review")
    eligible,groups,_=eligible_rows(metadata,set(KNOWN)|{x for v in OTHER.values() for x in v},include_train_empty=True)
    gate,pilot=old_manifests(eligible)
    selected,stats=choose_matches(eligible,gate+pilot,rows,review["photo_decisions"])
    if any(groups[r["location"]]!="train" for r in selected):
        raise ValueError("Non-training camera")
    output.mkdir(parents=True)
    target=output/"selection.json"
    target.write_text(encoded(selected))
    stats.update(selection_sha256=digest(target),prior_review_sha256=REVIEW_SHA,seed=SEED)
    (output/"summary.json").write_text(encoded(stats))
    print(encoded(stats))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("metadata","selection","review","output"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    select(a.metadata,a.selection,a.review,a.output)
