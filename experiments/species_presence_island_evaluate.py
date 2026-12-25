"""External paired presence evaluation with fixed score cutoffs and strict screen."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import time

from finder_audit.species_engine import encoder
from finder_audit.species_gate import load_presence
from species_gate_media import screen
from species_pilot_media import inspect_image
from species_pilot_selection import digest
from species_presence_heldout_evaluate import HEAD_SHA,training,review_pairs,metrics,low_chroma
from species_presence_island_media import PIN,load


def exact_within(hashes,ordinals):
    excluded=set()
    for key in ("file_sha256","pixel_sha256"):
        groups=defaultdict(list)
        for h,i in zip(hashes,ordinals):
            groups[h[key]].append(i)
        excluded.update(i for g in groups.values() if len(g)>1 for i in g)
    return excluded


def run(a):
    if digest(a.head)!=HEAD_SHA:
        raise ValueError("Frozen head hash mismatch")
    rows=load(a.selection)
    tr,tp,th=training(a.matched_selection,a.matched_media,a.train_media,json.loads(a.head.read_text()))
    if len({rows[i]["location"] for i in range(0,len(rows),2)})!=len(rows)//2 or any(rows[i]["location"]!=rows[i+1]["location"] for i in range(0,len(rows),2)):
        raise ValueError("Incomplete unique external location pairs")
    hf=a.media/"hashes.json"
    hdoc=json.loads(hf.read_text())
    review=json.loads(a.review.read_text())
    if hdoc["selection_sha256"]!=PIN or review["selection_sha256"]!=PIN or review["hashes_sha256"]!=digest(hf) or review.get("completed_before_predictions") is not True:
        raise ValueError("Unbound review")
    evidence=hdoc["evidence"]; decisions=review["photo_decisions"]
    prekeep=review_pairs(rows,evidence,decisions,set())
    avail=[i for i,e in enumerate(evidence) if "hashes" in e]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in avail]
    hashes=[inspect_image(p,rows[i]) for p,i in zip(paths,avail)]
    if hashes!=[evidence[i]["hashes"] for i in avail]:
        raise ValueError("External media changed")
    out=screen(tr+[rows[i] for i in avail],tp+paths,th+hashes)
    if not out["complete"] or out["cross_pairs"]!=len(tr)*len(avail):
        raise ValueError("Incomplete cross-source comparison")
    cross={avail[j-len(tr)-1]+1 for pair in out["pairs"] for j in pair if j>len(tr)}
    within=exact_within(hashes,[i+1 for i in avail])
    keep=review_pairs(rows,evidence,decisions,cross|within)
    a.output.mkdir()
    sf=a.output/"private-screen.json"
    sf.write_text(json.dumps({"selection_sha256":PIN,"review_sha256":digest(a.review),
                             "screen":out,"cross_excluded_ordinals":sorted(cross),
                             "within_exact_ordinals":sorted(within)},sort_keys=True,indent=2)+"\n")
    scores=[]; strata={"matched":[],"mismatched":[]}
    labels=Counter()
    start=time.perf_counter()
    if keep:
        feature=encoder(a.backbone)
        head=load_presence(a.head)
        start=time.perf_counter()
        for i in keep:
            ps=[a.media/"photos"/f"{j+1:04d}.jpg" for j in (i,i+1)]
            pair=tuple(float(head.scores(feature(p))[0]) for p in ps)
            scores.append(pair)
            strata["matched" if low_chroma(ps[0])==low_chroma(ps[1]) else "mismatched"].append(pair)
            labels[rows[i]["label"]]+=1
    summary={"selection_sha256":PIN,"head_sha256":HEAD_SHA,"review_sha256":digest(a.review),
             "screen_sha256":digest(sf),"training_pairs_reconstructed":len(tr)//2,
             "available_images":len(avail),"review_counts":dict(Counter(decisions)),
             "reviewed_complete_pairs":len(prekeep),"retained_complete_pairs":len(keep),
             "cross_pairs":out["cross_pairs"],"dhash_candidates":out["dhash_candidates"],
             "geometry_candidates":out["geometry_candidates"],"candidate_union":len(out["pairs"]),
             "exact_cross_groups":out["exact_cross_groups"],"cross_excluded_endpoints":len(cross),
             "within_exact_excluded_endpoints":len(within),
             "animal_labels":dict(labels),"metrics":metrics(scores),
             "low_chroma_strata":{k:metrics(v) for k,v in strata.items()},
             "elapsed_seconds":time.perf_counter()-start,"automatic_identifications":0,"threshold":None}
    (a.output/"metrics.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("selection","media","review","matched-selection","matched-media","train-media","head","backbone","output"):
        p.add_argument("--"+field,type=Path,required=True)
    run(p.parse_args())
