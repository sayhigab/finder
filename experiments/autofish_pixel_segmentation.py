"""Screen CPU foreground masks using fixed source boxes on eight AutoFish scenes.

No detector, training, species classification, or independent biological claim.
Source polygons are used only for scoring, never as prompt pixels.
"""
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import cv2
import numpy as np

from experiments.autofish_crop_contamination import (
    ANNOT, bounds, measure, raster, sha, slice_box, subregion,
)

PLAN = "217a48c6884c22e910b2d5105a3eb16758240cae08ae070cd33d0fb840da828e"
RECEIPT = "a1dcf17d46ed42b3734a0ee7c0bafc914abaee7c79aefb353237060886c7128b"
GROUPS = (10, 14, 20, 21)
METHODS = ("A_box", "C_box_veto", "G_rect", "H_center_seed", "D_oracle")
METRICS = ("retention", "rival_exclusive_fraction", "shared_fraction",
           "qualifies", "empty", "no_target", "background_fraction", "iou")


def selection():
    return [min((f"group_{g:02d}/{i:05d}.png" for i in frames),
                key=lambda n: hashlib.sha256(("finder-autofish-pixel-v1:" + n).encode()).hexdigest())
            for g in GROUPS for frames in (range(1, 41), range(41, 61))]


def grab(image, box, counts, seeded):
    """Compute foreground solely from pixels, target box and rival boxes."""
    x0,y0,x1,y1 = box
    h,w = image.shape[:2]
    px,py = math.ceil((x1-x0)*.12),math.ceil((y1-y0)*.12)
    crop = (max(0,x0-px),max(0,y0-py),min(w,x1+px),min(h,y1+py))
    cx,cy,_,_ = crop
    rgb = np.ascontiguousarray(image[slice_box(crop)])
    mask = np.full(rgb.shape[:2],cv2.GC_BGD,dtype=np.uint8)
    bgs = np.zeros((1,65),np.float64)
    fgs = np.zeros((1,65),np.float64)
    local = (x0-cx,y0-cy,x1-cx,y1-cy)
    roi = slice_box(local)
    if seeded:
        mask[roi] = cv2.GC_PR_FGD
        # central 20% of target box; FG seed only when no rival overlaps.
        dx,dy = (x1-x0)*.4,(y1-y0)*.4
        center=(math.ceil(x0+dx),math.ceil(y0+dy),math.floor(x1-dx),math.floor(y1-dy))
        valid = counts[slice_box(center)] == 1
        if not valid.any():
            return crop,np.zeros_like(mask,dtype=bool),"no_exclusive_center"
        block=mask[subregion(center,crop)]
        block[valid]=cv2.GC_FGD
        mode=cv2.GC_INIT_WITH_MASK
        rect=None
    else:
        mode=cv2.GC_INIT_WITH_RECT
        rect=(local[0],local[1],x1-x0,y1-y0)
    if (y1-y0)*(x1-x0)==mask.size:
        return crop,np.zeros_like(mask,dtype=bool),"no_context"
    cv2.setRNGSeed(0)
    try:
        cv2.grabCut(rgb,mask,rect,bgs,fgs,3,mode)
    except cv2.error as exc:
        # Fail the experiment: library errors are not biological abstentions.
        raise RuntimeError("GrabCut failed") from exc
    return crop,(mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD),None


def scores(inc,target,others):
    result=measure(inc,target,others)
    n=int(inc.sum())
    result["background_fraction"]=int((inc&~target&~others).sum())/n if n else 0.
    result["iou"]=int((inc&target).sum())/int((inc|target).sum())
    return result


def compare(image, annotations):
    h,w=image.shape[:2]
    boxes=[bounds(a["bbox"],w,h) for a in annotations]
    counts=np.zeros((h,w),np.uint8)
    for box in boxes:
        counts[slice_box(box)]+=1
    # Generate prompts before loading any reference polygons.
    predictions=[]
    for box in boxes:
        t=time.perf_counter()
        G=grab(image,box,counts,False)
        gtime=time.perf_counter()-t
        t=time.perf_counter()
        H=grab(image,box,counts,True)
        htime=time.perf_counter()-t
        predictions.append((G,H,gtime,htime))
    pieces=[raster(a,w,h) for a in annotations]
    mask_counts=np.zeros((h,w),np.uint8)
    for _,roi,mask in pieces:
        mask_counts[slice_box(roi)]+=mask
    output=[]
    for a,box,(_,roi,source),(G,H,gt,ht) in zip(annotations,boxes,pieces,predictions):
        # Common enclosing ROI includes all retained and leaked pixels, even outside the source bbox.
        regions=(box,roi,G[0],H[0])
        frame=(min(r[0] for r in regions),min(r[1] for r in regions),
               max(r[2] for r in regions),max(r[3] for r in regions))
        target=np.zeros((frame[3]-frame[1],frame[2]-frame[0]),bool)
        target[subregion(roi,frame)]=source
        others=mask_counts[slice_box(frame)]>target
        A=np.zeros_like(target)
        A[subregion(box,frame)]=True
        C=A&(counts[slice_box(frame)]==1)
        masks=[A,C]
        for r,m,_ in (G,H):
            full=np.zeros_like(target)
            full[subregion(r,frame)]=m
            masks.append(full)
        masks.append(target)
        output.append((a["fish_id"],{k:scores(m,target,others) for k,m in zip(METHODS,masks)},
                       {"G_rect":gt,"H_center_seed":ht},{"G_rect":G[2],"H_center_seed":H[2]}))
    return output


def aggregate(rows):
    ids=defaultdict(list)
    for group,fish,score,_,_ in rows:
        ids[(group,fish)].append(score)
    out={}
    for method in METHODS:
        out[method]={key:round(float(np.mean([np.mean([s[method][key] for s in ls]) for ls in ids.values()])),8)
                     for key in METRICS}
        for key in ("qualifies","empty","no_target"):
            out[method][key+"_appearances"]=sum(s[method][key] for _,_,s,_,_ in rows)
        out[method]["abstention_appearances"]=sum(bool(e.get(method)) for _,_,_,_,e in rows)
    return {"appearances":len(rows),"individuals":len(ids),"groups":len({r[0] for r in rows}),"methods":out}


def run(ann_path,plan_path,receipt_path,root):
    if (sha(ann_path),sha(plan_path),sha(receipt_path))!=(ANNOT,PLAN,RECEIPT):
        raise ValueError("Source, plan or receipt changed")
    plan=json.loads(plan_path.read_text())
    if plan["files"]!=selection():
        raise ValueError("Selection changed")
    receipt=json.loads(receipt_path.read_text())
    if [r["file"] for r in receipt]!=selection():
        raise ValueError("Incomplete or reordered receipt")
    d=json.loads(ann_path.read_text())
    images={i["file_name"]:i for i in d["images"]}
    by_image=defaultdict(list)
    for a in d["annotations"]:
        by_image[a["image_id"]].append(a)
    rows=defaultdict(list)
    cv2.setNumThreads(1)
    for entry in receipt:
        name=entry["file"]
        path=root/name
        if sha(path)!=entry["sha256"] or path.stat().st_size!=entry["bytes"]:
            raise ValueError("Image bytes differ")
        im=images[name]
        pixels=cv2.imread(str(path),cv2.IMREAD_COLOR)
        if pixels is None or pixels.shape!=(im["height"],im["width"],3):
            raise ValueError("Image decode/dimensions differ")
        cohort="separated" if int(Path(name).stem)<=40 else "touching"
        for fish,score,timing,errors in compare(pixels,by_image[im["id"]]):
            rows[cohort].append((im["group"],fish,score,timing,errors))
        print(f"Completed {name}",file=sys.stderr,flush=True)
    report={"schema":"finder-autofish-pixel-segmentation-v1","plan_sha256":PLAN,
            "annotation_sha256":ANNOT,"receipt_sha256":sha(receipt_path),"opencv":cv2.__version__,
            "scenes":len(receipt),"source_box_prompts":True,"training_performed":False,
            "species_accuracy":False,"independent_detection_test":False,
            "cohorts":{k:aggregate(ls) for k,ls in sorted(rows.items())}}
    timings={k:{m:{"median_seconds":round(float(np.median([r[3][m] for r in ls])),6),
                   "p90_seconds":round(float(np.percentile([r[3][m] for r in ls],90)),6)}
                for m in ("G_rect","H_center_seed")} for k,ls in sorted(rows.items())}
    return report,timings


if __name__=="__main__":
    if len(sys.argv)!=6:
        raise SystemExit("Usage: python -m experiments.autofish_pixel_segmentation annotations.json plan.json receipt.json pixels timing.json")
    *args,timing_file=map(Path,sys.argv[1:])
    report,timings=run(*args)
    timing_file.write_text(json.dumps(timings,sort_keys=True,indent=2)+"\n")
    print(json.dumps(report,indent=2,sort_keys=True,allow_nan=False))
