"""Compare locked full-frame and localized-crop rankers on Commons photos."""
import argparse
from collections import Counter
import json
from pathlib import Path
import time
import numpy as np
from threadpoolctl import threadpool_limits

from species_commons_selection import digest,write
from species_commons_media import PIN,load_selection
from species_oregon_eval import training,TRAIN_PIN,PINS as OREGON_PINS,distribution
from species_gate_media import screen
from species_localization_costa import within_exclusions
from species_pilot_media import inspect_image
from finder_audit.species_engine import LABELS,load_backbone,load_head,open_rgb,pooled_encoder
from finder_audit.species_localization import load_spatial,spatial_encoder,pixel_crop
from finder_audit.species_detector import load_detector,features14

REVIEW_PIN = "adcb466c02bfd46982aceb943cf8c84c25be153a992cf96636dc943fc879b0a4"
PINS={**OREGON_PINS,
      "SPECIES_ENGINE_LOCALIZATION_FULL_HEAD.json":"039e0a72ab3632f3399ef16c977981246ea66d0aed7de7f3100fa21e136b1cc6",
      "SPECIES_ENGINE_EXPANSION_FULL_HEAD.json":"96058c1a2df34561803c91dee4ad9151f510f74e593b69a8a8ff431dcfe6e338"}
VISIBLE="visible_label_concordant_single_animal"
DECISIONS={VISIBLE,"unclear_or_obscured","multiple_animals","possible_label_mismatch",
           "person_or_privacy_concern","non_photo","non_live_or_specimen","unavailable"}
CONTEXTS={"wild","captive","unknown"}


def ranking_metrics(labels,values):
    if len(labels)!=len(values):raise ValueError("Length mismatch")
    per={};unknown=[];wins=[]
    for label,scores in zip(labels,values):
        scores=np.asarray(scores,dtype=float)
        if scores.shape!=(len(LABELS),) or not np.isfinite(scores).all():raise ValueError("Invalid rank scores")
        order=np.argsort(-scores,kind="stable")
        if label not in LABELS:
            unknown.append(float(scores[order[0]]));wins.append(None);continue
        k=per.setdefault(label,{"n":0,"top1":0,"top3":0})
        target=LABELS.index(label)
        hit=int(order[0]==target);k["n"]+=1;k["top1"]+=hit;k["top3"]+=int(target in order[:3]);wins.append(hit)
    n=sum(x["n"] for x in per.values())
    out={"known_n":n,"top1":sum(v["top1"] for v in per.values()),"top3":sum(v["top3"] for v in per.values()),
         "macro_top1":float(np.mean([v["top1"]/v["n"] for v in per.values()])) if per else None,
         "macro_top3":float(np.mean([v["top3"]/v["n"] for v in per.values()])) if per else None,
         "by_label":per,"unknown_max_score":distribution(unknown),"unknown_ge_095":sum(x>=.95 for x in unknown),
         "accepted_identifications":0,"threshold":None}
    return out,wins


def paired(a,b):
    if len(a)!=len(b):raise ValueError("Length mismatch")
    d=[y-x for x,y in zip(a,b) if x is not None and y is not None]
    return [sum(x>0 for x in d),sum(x==0 for x in d),sum(x<0 for x in d)]


def evaluate(a):
    rows=load_selection(a.selection);hf=a.media/"hashes.json";rf=a.media/"review.json"
    if REVIEW_PIN is None or digest(rf)!=REVIEW_PIN:raise ValueError("No frozen review")
    h=json.loads(hf.read_text());r=json.loads(rf.read_text())
    if (h["selection_sha256"]!=PIN or r["selection_sha256"]!=PIN or r["hashes_sha256"]!=digest(hf)
            or r["completed_before_predictions"] is not True):raise ValueError("Review binding mismatch")
    records=h["records"];decisions=r["photo_decisions"];contexts=r["contexts"]
    if not len(rows)==len(records)==len(decisions)==len(contexts):raise ValueError("Review length mismatch")
    available=[i for i,v in enumerate(records) if v["hash"] is not None]
    paths=[a.media/"photos"/f"{i+1:04d}.jpg" for i in available]
    hashes=[inspect_image(p,rows[i]) for i,p in zip(available,paths)]
    if hashes!=[records[i]["hash"] for i in available]:raise ValueError("Media bytes differ")
    for i,d in enumerate(decisions):
        if d not in DECISIONS or contexts[i] not in CONTEXTS or (d=="unavailable")!=(i not in available):
            raise ValueError("Review conflict")
    tr,tp,th=map(list,zip(*training(a.training_root)))
    cross=screen(tr+[{"split":"external"} for _ in available],tp+paths,th+hashes)
    if not cross["complete"] or cross["cross_pairs"]!=len(tr)*len(available):raise ValueError("Incomplete cross screen")
    cross_ex={available[j-len(tr)-1] for pair in cross["pairs"] for j in pair if j>len(tr)}
    exact,near,npairs=within_exclusions(hashes,available,paths)
    retained=[i for i in available if decisions[i]==VISIBLE and i not in cross_ex|exact|near]
    a.output.mkdir()
    sf=a.output/"private-screen.json";write(sf,{"screen":cross,"cross_excluded":sorted(cross_ex),
                   "within_exact":sorted(exact),"within_dhash":sorted(near),"review_sha256":REVIEW_PIN})
    for n,p in PINS.items():
        if digest(a.artifacts/n)!=p:raise ValueError("Frozen model differs")
    import torch
    torch.set_num_threads(4)
    model=load_backbone(a.backbone)
    pool=pooled_encoder(model)
    loc1=load_spatial(a.artifacts/"SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json")
    loc2=load_detector(a.artifacts/"SPECIES_ENGINE_EXPANSION_DETECTOR.json")
    enc1=spatial_encoder(model);enc2=features14(model)
    heads={f"{v}_{scope}":load_head(a.artifacts/f"SPECIES_ENGINE_{prefix}_{scope.upper()}_HEAD.json")
           for v,prefix in (("v1","LOCALIZATION"),("v2","EXPANSION")) for scope in ("full","crop")}
    assert all(h.unvalidated and h.threshold is None for h in heads.values())
    vals={k:[] for k in heads};timings={k:0. for k in heads};labels=[]
    with threadpool_limits(limits=4):
        for i in retained:
            rgb=open_rgb(a.media/"photos"/f"{i+1:04d}.jpg");labels.append(rows[i]["label"])
            for v,loc,enc in (("v1",loc1,enc1),("v2",loc2,enc2)):
                for scope in ("full","crop"):
                    key=f"{v}_{scope}";t=time.perf_counter()
                    image=pixel_crop(rgb,loc.propose(enc(rgb))["box_xyxy_normalized"]) if scope=="crop" else rgb
                    vals[key].append(heads[key].scores(pool(image)));timings[key]+=time.perf_counter()-t
    metrics={};wins={}
    for k,v in vals.items():metrics[k],wins[k]=ranking_metrics(labels,v)
    counts=Counter(labels);known={k:n for k,n in counts.items() if k in LABELS}
    result={"selection_sha256":PIN,"review_sha256":REVIEW_PIN,"train_subset_sha256":TRAIN_PIN,
            "screen_sha256":digest(sf),"model_pins":PINS,"selected":len(rows),"available":len(available),
            "review_counts":dict(Counter(decisions)),"retained_by_label":dict(counts),
            "retained_context":dict(Counter(contexts[i] for i in retained)),
            "cross_pairs":cross["cross_pairs"],"cross_exact_groups":cross["exact_cross_groups"],
            "cross_dhash_pairs":cross["dhash_candidates"],"cross_sift_pairs":cross["geometry_candidates"],
            "cross_excluded_endpoints":len(cross_ex),"within_exact_excluded":len(exact),
            "within_dhash_pairs":npairs,"within_dhash_excluded":len(near),
            "rankings":metrics,"paired_top1_wins_ties_losses":{
                "v2_vs_v1_full":paired(wins["v1_full"],wins["v2_full"]),
                "v2_vs_v1_crop":paired(wins["v1_crop"],wins["v2_crop"]),
                "v1_crop_vs_full":paired(wins["v1_full"],wins["v1_crop"]),
                "v2_crop_vs_full":paired(wins["v2_full"],wins["v2_crop"])},
            "cpu_seconds_excluding_decode":timings,"distinct_retained_source_groups":len({rows[i]["group"] for i in retained}),
            "adequate_exploratory_support":sum(known.values())>=24 and sum(n>=4 for n in known.values())>=4,
            "automatic_identifications":0,"threshold":None}
    write(a.output/"metrics.json",result);print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("selection","media","training-root","artifacts","backbone","output"):
        p.add_argument("--"+field,required=True,type=Path)
    evaluate(p.parse_args())
