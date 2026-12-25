"""Evaluate frozen rankings only after the external cohort's review gate."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import time

import numpy as np
from finder_audit.species_engine import LABELS, load_head, encoder
from species_pilot_selection import digest
from species_external_media import SELECTED_SHA, load_selection, inspect, excluded_endpoints
from species_external_selection import KNOWN, UNKNOWN

HEAD_SHA="7cc91c0a4c3567fdcedc33c53be053a5586255df2f4c4b5dc50c62bb3bc87442"
CUTS=(.5,.8,.9,.95)
ACCEPTED={"visible_consistent_animal","visibly_empty"}
DECISIONS=ACCEPTED|{"unclear","possible_label_mismatch","multiple_animals","person","unavailable"}


def select_review(rows,screen,review):
    if screen["selection_sha256"]!=SELECTED_SHA or review["selection_sha256"]!=SELECTED_SHA:
        raise ValueError("Selection mismatch")
    if review.get("completed_before_predictions") is not True:
        raise ValueError("Review must be locked before predictions")
    decisions=review["photo_decisions"]
    if len(decisions)!=len(rows) or any(d not in DECISIONS for d in decisions):
        raise ValueError("Complete review required")
    evidence=screen["external"]
    if len(evidence)!=len(rows) or any(v["ordinal"]!=i for i,v in enumerate(evidence,1)):
        raise ValueError("Misaligned screen evidence")
    if len(screen["wcs_hashes"])!=240:
        raise ValueError("Incomplete training superset")
    available=[v["ordinal"] for v in evidence if "hashes" in v]
    expected_pairs=240*len(available)
    if (screen["geometry"]["total_cross_split_pairs"]!=expected_pairs or
            screen["geometry"]["processed_pairs"]!=expected_pairs or
            screen["dhash"]["processed_samples"]!=240+len(available)):
        raise ValueError("Incomplete comparison scope")
    exact,near=excluded_endpoints(screen["wcs_hashes"],[v["hashes"] for v in evidence if "hashes" in v],
                                 available,screen["dhash"],screen["geometry"])
    if exact!=screen["exact_external_excluded"] or near!=screen["near_external_excluded"]:
        raise ValueError("Screen exclusion mismatch")
    excluded=set(exact+near)
    keep=[]
    for i,(r,d,ev) in enumerate(zip(rows,decisions,evidence),1):
        if ("hashes" not in ev)!=(d=="unavailable"):
            raise ValueError("Review availability mismatch")
        if d in ACCEPTED:
            if (d=="visibly_empty")!=(r["category"]=="empty"):
                raise ValueError("Incorrect review category")
            if i not in excluded:
                keep.append(i)
    support=Counter(rows[i-1]["category"] for i in keep)
    locs={k:len({rows[i-1]["location"] for i in keep if rows[i-1]["category"]==k}) for k in KNOWN}
    passed=(all(support[k]>=4 and locs[k]>=2 for k in KNOWN) and
            sum(support[k] for k in UNKNOWN)>=10 and support["empty"]>=10)
    return keep,{"review_counts":dict(Counter(decisions)),"retained_support":dict(support),
                 "known_locations":locs,"gate_passed":passed,
                 "duplicate_endpoints_excluded":len(excluded)}


def metrics(rows,scores):
    if len(rows)!=len(scores):
        raise ValueError("Prediction length mismatch")
    counts=defaultdict(Counter)
    confusion=defaultdict(Counter)
    locations=defaultdict(list)
    groups=defaultdict(list)
    n=top1=top3=0
    for row,p in zip(rows,scores):
        p=np.asarray(p,dtype=float)
        if p.shape!=(len(LABELS),) or not np.isfinite(p).all() or (p<0).any() or not np.isclose(p.sum(),1):
            raise ValueError("Invalid probability vector")
        order=np.argsort(-p,kind="stable")
        category=row["category"]
        known=category in KNOWN
        group="known" if known else "empty" if category=="empty" else "unknown"
        hit=known and row["label"]==LABELS[order[0]]
        groups[group].append((float(p[order[0]]),bool(hit)))
        counts[category]["n"]+=1
        if known:
            n+=1
            top1+=int(hit)
            top3hit=row["label"] in {LABELS[i] for i in order[:3]}
            top3+=int(top3hit)
            counts[category]["top1"]+=int(hit)
            counts[category]["top3"]+=int(top3hit)
            confusion[row["label"]][LABELS[order[0]]]+=1
            locations[row["location"]].append(int(hit))
    if not n or set(known for known in KNOWN if counts[known]["n"])!=set(KNOWN):
        raise ValueError("Known class support missing")
    cuts={}
    for cutoff in CUTS:
        cuts[str(cutoff)]={}
        for group,values in groups.items():
            accepted=[hit for score,hit in values if score>=cutoff]
            cuts[str(cutoff)][group]={"n":len(values),"accepted":len(accepted),
                                     "correct_accepted":sum(accepted) if group=="known" else None}
    return {"known_n":n,"known_top1_correct":top1,"known_top3_correct":top3,
            "known_top1_accuracy":top1/n,"known_top3_accuracy":top3/n,
            "known_balanced_top1":float(np.mean([counts[k]["top1"]/counts[k]["n"] for k in KNOWN])),
            "known_location_macro_top1":float(np.mean([np.mean(v) for v in locations.values()])),
            "known_location_count":len(locations),"per_category_counts":{k:dict(v) for k,v in counts.items()},
            "confusion":{k:dict(v) for k,v in confusion.items()},
            "max_scores":{g:{"n":len(v),"mean":float(np.mean([s for s,_ in v])),
                             "median":float(np.median([s for s,_ in v])),"max":max(s for s,_ in v)}
                          for g,v in groups.items()},
            "fixed_cut_diagnostics":cuts,"uniform_random_top1":1/6,"uniform_random_top3":.5}


def run(selection,media,review_path,head_path,backbone,output):
    if output.exists():
        raise ValueError("Choose fresh output path")
    rows=load_selection(selection)
    screen_path=media/"private-screen.json"
    screen=json.loads(screen_path.read_text())
    review=json.loads(review_path.read_text())
    if review["screen_sha256"]!=digest(screen_path):
        raise ValueError("Review is not bound to screen")
    kept,summary=select_review(rows,screen,review)
    result={"selection_sha256":SELECTED_SHA,"screen_sha256":digest(screen_path),
            "review_sha256":digest(review_path),"head_sha256":digest(head_path),**summary,
            "head_threshold":None,"status":"blocked_before_predictions"}
    if result["head_sha256"]!=HEAD_SHA:
        raise ValueError("Frozen head hash mismatch")
    if summary["gate_passed"]:
        head=load_head(head_path)
        if not head.unvalidated or head.threshold is not None:
            raise ValueError("Expected training-only abstaining head")
        for i in kept:
            if inspect(media/"external"/f"{i:04d}.jpg")!=screen["external"][i-1]["hashes"]:
                raise ValueError("External image changed after screen")
        feature=encoder(backbone)
        start=time.perf_counter()
        scores=[]
        for i in kept:
            v=feature(media/"external"/f"{i:04d}.jpg")
            scores.append(head.scores(v))
            if head.classify(v)["status"]!="abstain":
                raise ValueError("Frozen head failed mandatory abstention")
        result.update(metrics([rows[i-1] for i in kept],scores))
        result["inference_seconds"]=time.perf_counter()-start
        result["status"]="external_ranking_evaluated_not_calibrated"
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("selection","media","review","head","backbone","output"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    run(a.selection,a.media,a.review,a.head,a.backbone,a.output)
