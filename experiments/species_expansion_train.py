"""Fixed development fit of the bounded detector and paired six-class rankers."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from PIL import ImageOps
from threadpoolctl import threadpool_limits

from finder_audit.species_detector import (
    SCHEMA, GRID, CHANNELS, Detector, bounded, features14, flip_box, network,
    training_target, predict,
)
from finder_audit.species_engine import (
    BACKBONE_NAME, BACKBONE_SHA256, LABELS, load_backbone, open_rgb, pooled_encoder,
)
from finder_audit.species_localization import normalized_box, pixel_crop, iou, load_spatial, spatial_encoder
from species_localization_train import load_training, fit_rank, ranking_metrics
from species_expansion_media import PIN, load_selection
from species_expansion_match_media import PIN as MATCH_PIN
from species_expansion_match_selection import REVIEW_SHA, VISIBLE, BLANK
from species_pilot_media import inspect_image
from species_pilot_selection import digest

MATCH_REVIEW_SHA = "7f191a4becd937b50acd983aa6060d99fba99329d4e7671a472bc0670f9015a2"


def reviewed_rows(selection,media,pin,review_pin):
    rows=load_selection(selection,pin)
    review_file=media/"review.json"
    hashes_file=media/"hashes.json"
    if digest(review_file)!=review_pin:
        raise ValueError("Locked review changed")
    review=json.loads(review_file.read_text())
    hashes=json.loads(hashes_file.read_text())
    if (review["selection_sha256"]!=pin or review["hashes_sha256"]!=digest(hashes_file) or
        hashes["selection_sha256"]!=pin or review["completed_before_predictions"] is not True or
        len(review["photo_decisions"])!=len(rows) or len(hashes["records"])!=len(rows)):
        raise ValueError("Unverified review")
    retained=[]
    for i,(row,d,h) in enumerate(zip(rows,review["photo_decisions"],hashes["records"]),1):
        path=media/"photos"/f"{i:04d}.jpg"
        if h["hash"] is None:
            if d!="unavailable":
                raise ValueError("Unavailable image reviewed as present")
            continue
        if inspect_image(path,row)!=h["hash"]:
            raise ValueError("Media changed")
        if d in (VISIBLE,BLANK):
            if (d==BLANK)!=(row["label"]=="empty" and row["bbox"] is None):
                raise ValueError("Review/label conflict")
            retained.append((row,path,h["hash"]))
    return retained


def dedup(entries):
    parent=list(range(len(entries)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    seen={}
    for i,(row,path,h) in enumerate(entries):
        for key in ("file_sha256","pixel_sha256"):
            value=(key,h[key])
            if value in seen:
                a,b=root(i),root(seen[value])
                if a!=b:
                    parent[max(a,b)]=min(a,b)
            else:
                seen[value]=i
    groups=defaultdict(list)
    for i in range(len(entries)):
        groups[root(i)].append(i)
    keep=[]
    conflicts=0
    for g in groups.values():
        if len({entries[i][0]["label"] for i in g})>1:
            conflicts+=len(g)
        else:
            keep.append(min(g))
    return [entries[i] for i in sorted(keep)],len(entries)-len(keep),conflicts


def fit_detector(x, boxes, provenance):
    import torch
    import torch.nn.functional as F
    torch.set_num_threads(4)
    torch.use_deterministic_algorithms(True)
    torch.manual_seed(42)
    x=np.asarray(x,dtype=np.float32)
    mean=x.mean(axis=(0,2,3),dtype=np.float64).astype(np.float32)
    scale=np.maximum(x.std(axis=(0,2,3),dtype=np.float64),1e-6).astype(np.float32)
    z=torch.from_numpy((x-mean[None,:,None,None])/scale[None,:,None,None])
    y=torch.zeros((len(x),GRID*GRID),dtype=torch.float32)
    target=torch.zeros((len(x),4),dtype=torch.float32)
    cells=torch.full((len(x),),-1,dtype=torch.long)
    for i,b in enumerate(boxes):
        if b is not None:
            c,v=training_target(b)
            cells[i]=c
            y[i,c]=1.
            target[i]=torch.from_numpy(v)
    model=network()
    optim=torch.optim.AdamW(model.parameters(),lr=.003,weight_decay=.01)
    generator=torch.Generator().manual_seed(42)
    for _epoch in range(60):
        for ids in torch.randperm(len(x),generator=generator).split(16):
            logits=model(z[ids])
            obj=logits[:,0].flatten(1)
            labels=y[ids]
            per=F.binary_cross_entropy_with_logits(obj,labels,reduction="none")
            pos=labels.bool()
            neg=~pos
            positives=cells[ids]>=0
            loss=0.5*per[neg].mean()
            if positives.any():
                selected=bounded(logits[:,1:])[positives].reshape(int(positives.sum()),4,-1)
                values=selected[torch.arange(len(selected)),:,cells[ids][positives]]
                loss=loss+0.5*per[pos].mean()+F.smooth_l1_loss(values,target[ids][positives])
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite detector training loss")
            optim.zero_grad(set_to_none=True)
            loss.backward()
            optim.step()
    payload={"schema":SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
             "grid":GRID,"status":"unvalidated_training_only","threshold":None,
             "mean":mean.tolist(),"scale":scale.tolist(),
             "weights":{k:v.detach().tolist() for k,v in model.state_dict().items()},**provenance}
    detector=Detector(payload)
    with torch.no_grad():
        expected=model(z[:16])
        actual=detector.model(z[:16])
        np.testing.assert_array_equal(expected.numpy(),actual.numpy())
    return payload,detector


def localization_metrics(proposals,boxes):
    overlaps=[iou(p["box_xyxy_normalized"],b) for p,b in zip(proposals,boxes) if b is not None]
    positives=[p["score"] for p,b in zip(proposals,boxes) if b is not None]
    negatives=[p["score"] for p,b in zip(proposals,boxes) if b is None]
    return {"positive_images":len(overlaps),"mean_iou":float(np.mean(overlaps)),
            "iou_gte_half":sum(v>=.5 for v in overlaps),
            "mean_positive_score":float(np.mean(positives)),
            "blank_images":len(negatives),
            "mean_blank_score":float(np.mean(negatives)) if negatives else None}


def run(a):
    if a.output.exists():
        raise ValueError("Choose a fresh output")
    rows,paths,indices,_=load_training(a.gate_selection,a.gate_media,a.gate_media/"private-train-review.json")
    original=[(rows[i],paths[i],inspect_image(paths[i],rows[i])) for i in indices]
    new=reviewed_rows(a.exp_selection,a.exp_media,PIN,REVIEW_SHA)
    supplemental=reviewed_rows(a.match_selection,a.match_media,MATCH_PIN,MATCH_REVIEW_SHA)
    entries,dropped,conflicts=dedup(original+new+supplemental)
    animal_loc={r["location"] for r,_,_ in entries if r["label"]!="empty"}
    blank_locations=set()
    filtered=[]
    for r,p,h in entries:
        if r["label"]=="empty":
            if r["location"] not in animal_loc or r["location"] in blank_locations:
                continue
            blank_locations.add(r["location"])
        filtered.append((r,p,h))
    entries=filtered
    known=[i for i,(r,_,_) in enumerate(entries) if r["label"] in LABELS]
    counts=Counter(entries[i][0]["label"] for i in known)
    if min(counts.get(l,0) for l in LABELS)<15:
        raise ValueError("Inadequate known-class training data")
    provenance={"selection_sha256":PIN,"review_sha256":REVIEW_SHA,
                "supplemental_selection_sha256":MATCH_PIN,"supplemental_review_sha256":MATCH_REVIEW_SHA,
                "prior_review_sha256":digest(a.gate_media/"private-train-review.json"),
                "train_subset_sha256":hashlib.sha256(json.dumps([h for _,_,h in entries],sort_keys=True).encode()).hexdigest()}
    rank_subset_sha256=hashlib.sha256(json.dumps([entries[i][2] for i in known],sort_keys=True).encode()).hexdigest()
    boxes=[None if r["bbox"] is None else normalized_box(r["bbox"],r["width"],r["height"]) for r,_,_ in entries]
    result={"status":"training_only_mandatory_abstention","original_reviewed_animals":len(original),
            "expansion_reviewed_rows":len(new),"supplemental_reviewed_rows":len(supplemental),
            "duplicates_removed":dropped,"conflicting_duplicate_rows":conflicts,
            "fit_rows":len(entries),"known_class_counts":dict(counts),"animal_locations":len(animal_loc),
            "matched_blank_locations":len(blank_locations),"in_sample_only":True,
            "validation_predictions":0,"test_predictions":0,"automatic_identifications":0,
            "threshold":None,"rank_train_subset_sha256":rank_subset_sha256,**provenance}
    start=time.perf_counter()
    model=load_backbone(a.backbone)
    pool=pooled_encoder(model)
    sp=features14(model)
    with threadpool_limits(limits=4):
        full=[]; crops=[]
        labels=[entries[i][0]["label"] for i in known]
        for i in known:
            rgb=open_rgb(entries[i][1])
            full.append(pool(rgb))
            crops.append(pool(pixel_crop(rgb,boxes[i])))
        fp,full_head,ferr=fit_rank(full,labels,known)
        cp,crop_head,cerr=fit_rank(crops,labels,known)
        rank_provenance={**provenance,"fit_cohort_sha256":provenance["train_subset_sha256"],
                         "train_subset_sha256":rank_subset_sha256}
        fp.update(rank_provenance); cp.update(rank_provenance)
        result.update(in_sample_full=ranking_metrics(full_head,full,labels),
                      in_sample_oracle_crop=ranking_metrics(crop_head,crops,labels),
                      rank_serialization_max_abs_errors=[ferr,cerr])
        payloads=[("full-head",fp),("crop-head",cp)]
        if len(blank_locations)>=10:
            features=[]; aug_boxes=[]
            for (_,p,_),b in zip(entries,boxes):
                rgb=open_rgb(p)
                features.extend([sp(rgb),sp(ImageOps.mirror(rgb))])
                aug_boxes.extend([b,None if b is None else flip_box(b)])
            detector_payload,detector=fit_detector(features,aug_boxes,provenance)
            proposals=detector.propose_many(np.stack(features[::2]))
            result["v2_train_smoke"]=localization_metrics(proposals,boxes)
            v1=load_spatial(a.v1)
            v1_encode=spatial_encoder(model)
            old=[v1.propose(v1_encode(open_rgb(p))) for _,p,_ in entries]
            result["v1_development_comparator"]=localization_metrics(old,boxes)
            learned=[pool(pixel_crop(open_rgb(entries[i][1]),proposals[i]["box_xyxy_normalized"])) for i in known]
            result["in_sample_learned_crop"]=ranking_metrics(crop_head,learned,labels)
            result["detector_status"]="fit_training_only"
            smoke=predict(open_rgb(entries[known[0]][1]),detector,crop_head,sp,pool)
            assert smoke["status"]=="abstain" and smoke["scientific_name"] is None
            payloads.append(("detector",detector_payload))
        else:
            result["detector_status"]="blocked_insufficient_matched_blank_locations"
    result["seconds"]=time.perf_counter()-start
    import torch,torchvision,sklearn
    result["runtime"]={"torch":torch.__version__,"torchvision":torchvision.__version__,"sklearn":sklearn.__version__,"numpy":np.__version__}
    a.output.mkdir()
    for name,payload in payloads:
        path=a.output/(name+".json")
        path.write_text(json.dumps(payload,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
        result[name+"_sha256"]=digest(path)
        result[name+"_bytes"]=path.stat().st_size
    (a.output/"metrics.json").write_text(json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("gate-selection","gate-media","exp-selection","exp-media","match-selection","match-media","backbone","v1","output"):
        p.add_argument("--"+name,type=Path,required=True)
    run(p.parse_args())
