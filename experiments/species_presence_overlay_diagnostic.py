"""Compare fixed footer masks without changing the locked challenge's exclusions."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from finder_audit.geometric_duplicates import geometric_candidates
from species_presence_heldout_evaluate import training, HEAD_SHA, review_pairs
from species_presence_heldout_media import load, PIN
from species_pilot_selection import digest
from species_pilot_media import inspect_image

REGIONS=((0,0,1,.12),(0,.88,1,1))

def run(a):
    rows=load(a.selection)
    if digest(a.head)!=HEAD_SHA:
        raise ValueError("Head mismatch")
    tr,tp,th=training(a.matched_selection,a.matched_media,a.train_media,json.loads(a.head.read_text()))
    hf=a.media/"hashes.json"
    ev=json.loads(hf.read_text())
    rv=json.loads(a.review.read_text())
    sf=json.loads(a.screen.read_text())
    if (rv["selection_sha256"]!=PIN or sf["selection_sha256"]!=PIN or
        rv["hashes_sha256"]!=digest(hf) or sf["review_sha256"]!=digest(a.review)):
        raise ValueError("Evidence mismatch")
    avail=[i for i,e in enumerate(ev["evidence"]) if "hashes" in e]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in avail]
    hashes=[inspect_image(p,rows[i]) for p,i in zip(paths,avail)]
    if hashes!=[ev["evidence"][i]["hashes"] for i in avail]:
        raise ValueError("Media changed")
    samples=[SimpleNamespace(path=p,split=r["split"]) for p,r in zip(tp+paths,tr+[rows[i] for i in avail])]
    cross=sf["screen"]["cross_pairs"]
    geom=geometric_candidates(samples,max_pairs=cross,max_matches=cross,exclude_regions=REGIONS)
    if not geom["search_complete"] or geom["processed_pairs"]!=cross:
        raise ValueError("Incomplete masked scan")
    original=sf["screen"]["candidate_union"] if "candidate_union" in sf["screen"] else len(sf["screen"]["pairs"])
    # Do not make any new duplicate or acceptance decisions from masked scores.
    geom_pairs={tuple(sorted((p["first_sample"],p["second_sample"]))) for p in geom["candidates"]}
    prior_pairs={tuple(p) for p in sf["screen"]["pairs"]}
    annotated=[r for r in tr+[rows[i] for i in avail] if r["bbox"] is not None]
    intersect=sum(r["bbox"][1] < .12*r["height"] or r["bbox"][1]+r["bbox"][3] > .88*r["height"] for r in annotated)
    summary={"selection_sha256":PIN,"locked_screen_sha256":digest(a.screen),"regions":[list(r) for r in REGIONS],
             "cross_pairs":cross,"full_frame_candidate_union":original,
             "full_frame_geometry_candidates":sf["screen"]["geometry_candidates"],
             "masked_geometry_candidates":len(geom_pairs),"masked_outside_original_union":len(geom_pairs-prior_pairs),
             "annotated_boxes":len(annotated),"boxes_intersecting_excluded_bands":intersect,
             "candidate_decisions_changed":False,"new_predictions":0}
    a.output.write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("selection","media","review","matched-selection","matched-media","train-media","head","screen","output"):
        p.add_argument("--"+k,type=Path,required=True)
    run(p.parse_args())
