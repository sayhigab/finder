"""Evaluate frozen V1/V2 on reviewed, leakage-screened unknown mammals."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from threadpoolctl import threadpool_limits

from species_oregon_selection import PIN,digest,write
from species_oregon_media import load_selection
from species_gate_media import screen
from species_localization_costa import within_exclusions
from species_localization_train import load_training
from species_expansion_train import reviewed_rows,dedup,MATCH_REVIEW_SHA
from species_expansion_media import PIN as EXP_PIN
from species_expansion_match_media import PIN as MATCH_PIN
from species_expansion_match_selection import REVIEW_SHA,VISIBLE,BLANK
from species_pilot_media import inspect_image
from finder_audit.species_engine import load_backbone,open_rgb,load_head,pooled_encoder,LABELS
from finder_audit.species_detector import load_detector,features14
from finder_audit.species_localization import load_spatial,spatial_encoder,normalized_box,pixel_crop,iou

REVIEW_PIN="865eb283c90775e1292a264a2abb21f4a960936f8c1738ffe62975b9f1dc2044"
TRAIN_PIN="a043cf7c7ac166d74d44ba4dfc141beabe8518dcc3442ac59e470c51d8358224"
PINS={
    "SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json":"c653ea202840ad2d12ee3b03076a013000caba4152aaf0baddceffdb6d570b89",
    "SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json":"dd9d1f192ffba1ea625c6ec589d5bd1c203722955d21f874ad449371b0bbd3dc",
    "SPECIES_ENGINE_EXPANSION_DETECTOR.json":"e39e22f457d3aaeb0f22bb7f0f870bd75b04286f707cae9535a96aac93e19cf0",
    "SPECIES_ENGINE_EXPANSION_CROP_HEAD.json":"e4ab6e4b881d99c4ee6b00a79c721005573f98da14040a34c9654330d65528e8",
}


def training(root):
    stem=root/"species-gate-media"
    rows,paths,indices,_=load_training(root/"species-gate-selection/selection.json",stem,stem/"private-train-review.json")
    original=[(rows[i],paths[i],inspect_image(paths[i],rows[i])) for i in indices]
    new=reviewed_rows(root/"species-expansion-selection/selection.json",root/"species-expansion-media",EXP_PIN,REVIEW_SHA)
    extra=reviewed_rows(root/"species-expansion-match-selection/selection.json",root/"species-expansion-match-media",MATCH_PIN,MATCH_REVIEW_SHA)
    entries,_,_=dedup(original+new+extra)
    positive={r["location"] for r,_,_ in entries if r["label"]!="empty"}
    blanks=set(); fit=[]
    for r,p,h in entries:
        if r["label"]=="empty":
            if r["location"] not in positive or r["location"] in blanks:
                continue
            blanks.add(r["location"])
        fit.append((r,p,h))
    if (len(fit)!=268 or hashlib.sha256(json.dumps([h for _,_,h in fit],sort_keys=True).encode()).hexdigest()!=TRAIN_PIN):
        raise ValueError("Training media differ from frozen V2 fit")
    return fit


def center_inside(proposal,truth):
    x=(truth[0]+truth[2])/2; y=(truth[1]+truth[3])/2
    return bool(proposal[0]<=x<=proposal[2] and proposal[1]<=y<=proposal[3])


def distribution(a):
    return dict(n=len(a),mean=float(np.mean(a)) if a else None,median=float(np.median(a)) if a else None,
                minimum=float(min(a)) if a else None,maximum=float(max(a)) if a else None)


def metrics(pred,truth,labels):
    overlap=[iou(p,t) for p,t in zip(pred,truth)]
    return {**distribution(overlap),"iou_gte_half":sum(v>=.5 for v in overlap),
            "true_center_inside":sum(center_inside(p,t) for p,t in zip(pred,truth)),
            "by_category":{label:{"n":labels.count(label),"iou_gte_half":sum(v>=.5 for v,l in zip(overlap,labels) if l==label)}
                           for label in sorted(set(labels))}}


def evaluate(a):
    rows=load_selection(a.selection)
    hf=a.media/"hashes.json";rf=a.media/"review.json"
    hashes=json.loads(hf.read_text());review=json.loads(rf.read_text())
    if (digest(rf)!=REVIEW_PIN or review["selection_sha256"]!=PIN or hashes["selection_sha256"]!=PIN
            or review["hashes_sha256"]!=digest(hf) or review["completed_before_predictions"] is not True):
        raise ValueError("Review not locked")
    records=hashes["records"];decisions=review["photo_decisions"]
    if len(records)!=len(rows) or len(decisions)!=len(rows):
        raise ValueError("Incomplete media review")
    available=[i for i,r in enumerate(records) if r["hash"] is not None]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in available]
    eh=[inspect_image(p,rows[i]) for i,p in zip(available,paths)]
    if eh!=[records[i]["hash"] for i in available]:
        raise ValueError("Media differ")
    for i,d in enumerate(decisions):
        if d not in (VISIBLE,BLANK,"unclear_or_obscured","unavailable","multiple_animals","possible_label_mismatch","person_or_privacy_concern"):
            raise ValueError("Invalid decision")
        if (d=="unavailable")!=(i not in available) or (d==VISIBLE and rows[i]["bbox"] is None) or (d==BLANK and rows[i]["label"]!="empty"):
            raise ValueError("Review conflict")
    fit=training(a.training_root)
    tr,tp,th=map(list,zip(*fit))
    cross=screen(tr+[{"split":"external"} for _ in available],tp+paths,th+eh)
    if not cross["complete"] or cross["cross_pairs"]!=len(tr)*len(paths):
        raise ValueError("Cross-source duplicate search incomplete")
    cross_ex={available[j-len(tr)-1] for pair in cross["pairs"] for j in pair if j>len(tr)}
    exact,near,npairs=within_exclusions(eh,available,paths)
    excluded=cross_ex|exact|near
    retained=[i for i in available if decisions[i] in (VISIBLE,BLANK) and i not in excluded]
    a.output.mkdir()
    sf=a.output/"private-screen.json"
    write(sf,{"screen":cross,"cross_excluded":sorted(cross_ex),"within_exact":sorted(exact),
              "within_dhash":sorted(near),"review_sha256":REVIEW_PIN})
    for name,pin in PINS.items():
        if digest(a.artifacts/name)!=pin:
            raise ValueError("Frozen model changed")
    import torch
    torch.set_num_threads(4)
    model=load_backbone(a.backbone)
    v1=load_spatial(a.artifacts/"SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json")
    v2=load_detector(a.artifacts/"SPECIES_ENGINE_EXPANSION_DETECTOR.json")
    enc1=spatial_encoder(model);enc2=features14(model);pool=pooled_encoder(model)
    rank1=load_head(a.artifacts/"SPECIES_ENGINE_LOCALIZATION_CROP_HEAD.json")
    rank2=load_head(a.artifacts/"SPECIES_ENGINE_EXPANSION_CROP_HEAD.json")
    assert rank1.unvalidated and rank2.unvalidated and rank1.threshold is None and rank2.threshold is None
    truth=[];labels=[];p1=[];p2=[];blank1=[];blank2=[];pos1=[];pos2=[];s1=[];s2=[];time1=0.;time2=0.
    with threadpool_limits(limits=4):
        for i in retained:
            rgb=open_rgb(a.media/"photos"/f"{i+1:04d}.jpg")
            t=time.perf_counter();o1=v1.propose(enc1(rgb));time1+=time.perf_counter()-t
            t=time.perf_counter();o2=v2.propose(enc2(rgb));time2+=time.perf_counter()-t
            b1=o1["box_xyxy_normalized"];b2=o2["box_xyxy_normalized"]
            s1.append(float(rank1.scores(pool(pixel_crop(rgb,b1))).max()))
            s2.append(float(rank2.scores(pool(pixel_crop(rgb,b2))).max()))
            if rows[i]["bbox"] is None:
                blank1.append(o1["score"]);blank2.append(o2["score"]);continue
            truth.append(normalized_box(rows[i]["bbox"],rows[i]["width"],rows[i]["height"]))
            labels.append(rows[i]["label"]);p1.append(b1);p2.append(b2);pos1.append(o1["score"]);pos2.append(o2["score"])
    pairs=[iou(b,t)-iou(a,t) for a,b,t in zip(p1,p2,truth)]
    result={"selection_sha256":PIN,"review_sha256":REVIEW_PIN,"train_subset_sha256":TRAIN_PIN,
            "screen_sha256":digest(sf),"model_pins":PINS,"selected":len(rows),"available":len(available),
            "review_counts":dict(Counter(decisions)),
            "reviewed_by_label":dict(Counter(rows[i]["label"] for i,d in enumerate(decisions) if d in (VISIBLE,BLANK))),
            "retained_by_label":dict(Counter(rows[i]["label"] for i in retained)),
            "cross_pairs":cross["cross_pairs"],"cross_exact_groups":cross["exact_cross_groups"],
            "cross_dhash_pairs":cross["dhash_candidates"],"cross_sift_pairs":cross["geometry_candidates"],
            "cross_union":len(cross["pairs"]),"cross_excluded_endpoints":len(cross_ex),
            "within_exact_excluded":len(exact),"within_dhash_pairs":npairs,"within_dhash_excluded":len(near),
            "v1":metrics(p1,truth,labels),"v2":metrics(p2,truth,labels),
            "whole_frame":metrics([[0.,0.,1.,1.]]*len(truth),truth,labels),
            "paired_v2_iou_wins_ties_losses":[sum(x>1e-12 for x in pairs),sum(abs(x)<=1e-12 for x in pairs),sum(x< -1e-12 for x in pairs)],
            "positive_scores_v1":distribution(pos1),"positive_scores_v2":distribution(pos2),
            "blank_scores_v1":distribution(blank1),"blank_scores_v2":distribution(blank2),
            "unknown_or_blank_rank_max_v1":distribution(s1),"unknown_or_blank_rank_max_v2":distribution(s2),
            "v1_localization_cpu_seconds":time1,"v2_localization_cpu_seconds":time2,
            "distinct_retained_locations":len({rows[i]["location"] for i in retained}),
            "adequate_exploratory_support":len(truth)>=24 and len(set(labels))>=8,
            "automatic_identifications":0,"threshold":None,"matched_blank_test":False}
    write(a.output/"metrics.json",result);print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("selection","media","training-root","artifacts","backbone","output"):
        p.add_argument("--"+field,required=True,type=Path)
    evaluate(p.parse_args())
