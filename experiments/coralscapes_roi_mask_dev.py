"""Test one native context crop alternative on separate frozen reef clips."""
import argparse
import io
import json
from pathlib import Path
import socket
from unittest.mock import patch
from collections import defaultdict, Counter

import numpy as np
from PIL import Image
from experiments.coralscapes_box_mask_dev import (
    METADATA, SELECTION, DATASET_REVISION, raw_pin, canonical_rows, read_row,
    choose_instances, box_of, box_fill, classic,
)
from experiments.acanthurus_field_mask_comparison import MobileMask, score, offline, ENCODER, DECODER, REVISION
from experiments.acanthurus_controlled_silhouette_replay import mask_ratios

PLAN="e70c560d1c2352b745e03966b7a6f87c3db7820abc16e583236866029eab6587"
ROI_SELECTION="b9234a853ba4cba857081db6a8a00336f2dc651442c818f3b710397521641298"
METHODS=("box_fill","grabcut_global","mobilesam_global","grabcut_native_roi","mobilesam_native_roi")


def fresh_rows(rows, preceding):
    if preceding!=canonical_rows(rows):
        raise ValueError("Prior row selection changed")
    def clip(r):return r["stem"].rsplit("_",1)[0]
    seen={clip(r) for r in preceding}
    groups=defaultdict(list)
    for r in rows:
        if clip(r) not in seen:groups[r["site"]].append(r)
    if len(groups)!=5 or any(not rs for rs in groups.values()):
        raise ValueError("New clip scope changed")
    return [rs[len(rs)//2] for _,rs in sorted(groups.items())]


def roi_box(rect,size):
    x,y,X,Y=rect;w,h=size
    dx,dy=X-x,Y-y
    roi=[max(0,x-dx),max(0,y-dy),min(w,X+dx),min(h,Y+dy)]
    local=[x-roi[0],y-roi[1],X-roi[0],Y-roi[1]]
    return roi,local


def project_mask(mask,roi,native_size,output_size):
    if mask is None:return None
    x,y,X,Y=roi;w,h=native_size
    if mask.shape!=(Y-y,X-x):
        raise ValueError("Local mask shape differs")
    canvas=np.zeros((h,w),dtype=np.uint8);canvas[y:Y,x:X]=mask
    return np.asarray(Image.fromarray(canvas).resize(output_size,Image.Resampling.NEAREST),dtype=bool)


def stats(results):
    out={}
    for name in METHODS:
        v=[r[name] for r in results]
        iou=[r["iou_each_reader"][0] if "iou_each_reader" in r else 0.0 for r in v]
        out[name]={"evaluated":len(v),"passes":sum(r["pass"] for r in v),
                   "empty_masks":sum("iou_each_reader" not in r for r in v),
                   "median_iou_empty_as_zero":round(float(np.median(iou)),6) if iou else None}
    return out


def audit(folder,base,acquisition_sha,weights):
    raw_pin(folder/"plan.json",PLAN)
    rows=json.loads(raw_pin(base/"metadata-private.json",METADATA))
    prior=json.loads(raw_pin(base/"selection-private.json",SELECTION))
    selection=json.loads(raw_pin(folder/"selection-private.json",ROI_SELECTION))
    if selection!=fresh_rows(rows,prior):raise ValueError("New selection changed")
    records=json.loads(raw_pin(folder/"acquisition-private.json",acquisition_sha))
    if len(records)!=len(selection):raise ValueError("Missing assets")
    outcomes=[];counts=Counter()
    with patch.object(socket.socket,"connect",offline),patch.object(socket.socket,"connect_ex",offline),patch.object(socket,"create_connection",offline):
        sam=MobileMask(weights)
        for row,record in zip(selection,records):
            global_im,native_ids,resized_ids=read_row(folder,row,record)
            native_raw=raw_pin(folder/"assets"/record["image"]["filename"],record["image"]["sha256"])
            with Image.open(io.BytesIO(native_raw)) as src:native_im=src.convert("RGB")
            chosen=choose_instances(native_ids,resized_ids)
            counts["native_fish_instances"]+=int(np.count_nonzero((np.unique(native_ids)>=50000)&(np.unique(native_ids)<52000)))
            if not chosen:counts["no_retained_view"]+=1;continue
            counts["retained_view"]+=1
            emb,scaled=sam.embed(global_im)
            for kind,i,area in chosen:
                ref=resized_ids==i;native_ref=native_ids==i
                if np.count_nonzero(ref)!=area:raise ValueError("Frozen reference changed")
                rect=box_of(ref);roi,local=roi_box(box_of(native_ref),native_im.size)
                crop=native_im.crop(roi)
                re,rs=sam.embed(crop)
                pred={"box_fill":box_fill(global_im.size,rect),
                      "grabcut_global":classic(global_im,rect),
                      "mobilesam_global":sam.mask(emb,scaled,global_im.size,rect),
                      "grabcut_native_roi":project_mask(classic(crop,local),roi,native_im.size,global_im.size),
                      "mobilesam_native_roi":project_mask(sam.mask(re,rs,crop.size,local),roi,native_im.size,global_im.size)}
                ref_ratios=[mask_ratios(ref)]
                outcomes.append({"kind":kind,"area":area,"routes":{k:score(v,[ref],ref_ratios) for k,v in pred.items()}})
    return {"schema":"finder-coralscapes-native-roi-dev-v1","usage":"development_external_generic_not_species",
            "dataset_revision":DATASET_REVISION,"selected_new_views":len(selection),"distinct_clip_name_proxies":len(selection),
            "site_labels_overlap_prior":True,"retained_views":counts["retained_view"],"no_retained_views":counts["no_retained_view"],
            "native_fish_instances_selected_views":counts["native_fish_instances"],
            "evaluated_instances":len(outcomes),"methods":stats([r["routes"] for r in outcomes]),
            "by_size_selection":{k:stats([r["routes"] for r in outcomes if r["kind"]==k]) for k in ("large","small")},
            "selected_area_range":[min(r["area"] for r in outcomes),max(r["area"] for r in outcomes)] if outcomes else None,
            "reference_box_oracle":True,"training_performed":False,"independence_certified":False,
            "scientific_species_validation":False,"inference_eligible":False,"status":"abstain","identified_taxon":None,
            "supported_taxonomic_rank":None,"confidence":None,"plan_sha256":PLAN,"selection_sha256":ROI_SELECTION,
            "acquisition_sha256":acquisition_sha,"mobilesam_revision":REVISION,"encoder_sha256":ENCODER,"decoder_sha256":DECODER}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",type=Path,required=True)
    p.add_argument("--prior-folder",type=Path,required=True)
    p.add_argument("--acquisition-sha256",required=True)
    p.add_argument("--weights-folder",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.private_folder,a.prior_folder,a.acquisition_sha256,a.weights_folder),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
