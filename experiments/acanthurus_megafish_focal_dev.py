"""Retrospective development localization of a reviewed focal fish; no taxon inference."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import statistics
import time

from finder_audit import naso_field_head as h,naso_field_views as v
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_components as c
import afsc_megafish_retrospective as m
import acanthurus_peduncle_review as bank

PLAN="2056b1655713702ceebe10ce2a2dcac9062e7d633d8fe86432f6354beef997da"
MODES=("full","tiles","oracle")


def tile_rectangles(w,ht):
    if type(w) is not int or type(ht) is not int or min(w,ht)<2:
        raise ValueError("Invalid source dimensions")
    tw=math.ceil(.60*w);th=math.ceil(.60*ht)
    return [(x,y,x+tw,y+th) for y in (0,ht-th) for x in (0,w-tw)]


def focal_rect(w,ht,box):
    x0,y0,x1,y1=box
    return (x0*w//1000,y0*ht//1000,(x1*w+999)//1000,(y1*ht+999)//1000)


def infer_rect(session,image,rect):
    x0,y0,x1,y1=rect
    arr,meta=m.letterbox(image.crop(rect))
    score,kept,padding=m.postprocess(session.run(["pred"],{"images":arr})[0],meta)
    return [(conf,idx,(b[0]+x0,b[1]+y0,b[2]+x0,b[3]+y0)) for conf,idx,b in kept]


def merge_detections(groups):
    candidates=[(score,j,i,box) for j,group in enumerate(groups) for score,i,box in group]
    keep=[]
    for score,j,i,box in sorted(candidates,key=lambda d:(-d[0],d[1],d[2])):
        if not any(m.intersection_over_union(box,x[3])>=m.NMS for x in keep):
            keep.append((score,j,i,box))
    return [(score,(j,i),box) for score,j,i,box in keep]


def describe(kept,focal):
    if not kept:
        return {"detected":0,"top_center":0,"top_iou50":0,"any_iou50":0,"detections":0}
    top=kept[0][2]
    x=(top[0]+top[2])/2;y=(top[1]+top[3])/2
    return {"detected":1,"top_center":int(focal[0]<=x<=focal[2] and focal[1]<=y<=focal[3]),
            "top_iou50":int(m.intersection_over_union(top,focal)>=.5),
            "any_iou50":int(any(m.intersection_over_union(d[2],focal)>=.5 for d in kept)),
            "detections":len(kept)}


def run(plan,root,graph):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Frozen plan mismatch")
    session=m.build_session(graph)
    result={mode:Counter() for mode in MODES}
    strata={mode:{} for mode in MODES}
    times={mode:[] for mode in MODES}
    represented=set()
    with v._root_fd(root) as fd:
        obj,rows,boxes,_=s.reviewed_gallery(fd,bank.REGISTRY,bank.REG_PIN,bank.BOXES,bank.BOX_PIN,
                [bank.REGISTRY,bank.BOXES,bank.HOLDS],bank.HOLDS,bank.HOLD_PIN,require_context_holds=True)
        if len(rows)!=14:
            raise ValueError("Unexpected gallery support")
        components=c.components(obj["rows"],c.CURRENT_POLICY)
        for row in rows:
            raw=v._private_read(fd,row["file"],h.MAX_IMAGE_BYTES,"development original")
            if h._digest(raw)!=row["sha256"] or len(raw)!=row["bytes"]:
                raise ValueError("Development source changed")
            image=v._image(raw)
            w,ht=image.size
            focal=focal_rect(w,ht,boxes[row["record_id"]])
            if focal[2]-focal[0]<160 or focal[3]-focal[1]<90:
                raise ValueError("Invalid reviewed focal crop")
            represented.add(components[row["record_id"]])
            rects={"full":[(0,0,w,ht)],"tiles":tile_rectangles(w,ht),"oracle":[focal]}
            for mode in MODES:
                start=time.perf_counter()
                groups=[infer_rect(session,image,q) for q in rects[mode]]
                kept=groups[0] if mode!="tiles" else merge_detections(groups)
                times[mode].append(time.perf_counter()-start)
                d=describe(kept,focal)
                result[mode].update({"images":1,**d})
                strata[mode].setdefault(row["modality"],Counter()).update({"images":1,**d})
    return {"schema":"finder-acanthurus-megafish-focal-dev-v1","plan_sha256":PLAN,
            "model_sha256":m.GRAPH,"registry_sha256":bank.REG_PIN,"boxes_sha256":bank.BOX_PIN,
            "hold_sha256":bank.HOLD_PIN,"images":14,"distinct_declared_components":len(represented),
            "confidence_threshold":float(m.CUT),"nms_iou":m.NMS,
            "modes":{mode:{"all":dict(result[mode]),"by_modality":{k:dict(v) for k,v in sorted(strata[mode].items())},
                           "median_seconds":statistics.median(times[mode])} for mode in MODES},
            "all_images_positive_focal":True,"oracle_is_privileged":True,"previously_viewed_development":True,
            "independence_certified":False,"training_overlap_unverified":True,
            "production_gate":False,"scientific_validation":False,"species_validation":False,"brazilian_independent_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("root",type=Path);p.add_argument("graph",type=Path)
    a=p.parse_args();print(json.dumps(run(a.plan,a.root,a.graph),indent=2,sort_keys=True,allow_nan=False))
