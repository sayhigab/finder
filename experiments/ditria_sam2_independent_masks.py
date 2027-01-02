"""Compare conditional SAM2 masks with a pre-SAM manual underwater source.

Source boxes are supplied; this is neither a detector nor a species benchmark.
Deployments, not appearances, carry equal weight; no longitudinal fish IDs available.
"""
from collections import Counter, defaultdict
import csv
import hashlib
import itertools
import json
from pathlib import Path
import sys
import time

import cv2
import numpy as np
from PIL import Image

from experiments.autofish_crop_contamination import bounds,raster,sha,slice_box
from experiments.autofish_pixel_segmentation import scores,METRICS
from experiments.autofish_sam2_screen import MODEL_RECEIPT,verify_receipt

ANNOT="a3c00a8daac05f4bb66c98952bb7893cf1e479d474ef29c3a58166af440fa533"
META="646fa427b29f67c14a842704f56319fcda88c18a85a3da3158d7229e24cc6705"
PLAN="561acd413dd5b4f24f05df1454668e82dffecc85db8bdea443ff2ffa30d254f5"
# Filled from publisher bytes after original fixed selection and before inference.
PHOTOS_RECEIPT="94576cc5fad553d68e35adffa1b1bd98acc77fa26453b4fb63d5b1787b1b85e7"
METHODS=("A_box","C_box_veto","S_sam2_box")


def overlap(a,b):
    x,y,w,h=a["bbox"];xx,yy,ww,hh=b["bbox"]
    return min(x+w,xx+ww)>max(x,xx) and min(y+h,yy+hh)>max(y,yy)


def selection(data,meta):
    groups=defaultdict(set)
    for m in meta.values():
        groups[m["deployment"]].add(m["suggested_use"])
    test={k for k,v in groups.items() if v in ({"test"},{"novel_test"})}
    by_image=defaultdict(list)
    for a in data["annotations"]:
        by_image[a["image_id"]].append(a)
    pools=defaultdict(list)
    for i in data["images"]:
        m=meta[i["file_name"]]
        if m["deployment"] not in test:
            continue
        rows=by_image[i["id"]]
        if not rows or any(a["iscrowd"]!=0 for a in rows):
            continue
        k="overlap" if any(overlap(a,b) for a,b in itertools.combinations(rows,2)) else "nonoverlap"
        pools[(m["deployment"],k)].append(i["file_name"])
    out=[]
    for g in sorted(test):
        for k in ("nonoverlap","overlap"):
            pool=pools[(g,k)]
            name=min(pool,key=lambda x:hashlib.sha256(("finder-ditria-sam2-v1:"+x).encode()).hexdigest()) if pool else None
            out.append({"deployment":g,"split":next(iter(groups[g])),"stratum":k,"file_name":name,"pool_size":len(pool)})
    return out,groups,by_image


def compare(annotations,pred,w,h):
    if pred.shape!=(len(annotations),h,w) or pred.dtype!=bool:
        raise ValueError("Prediction shape/type changed")
    pieces=[raster(a,w,h) for a in annotations]
    gc=np.zeros((h,w),np.uint8)
    bc=np.zeros((h,w),np.uint8)
    for box,roi,m in pieces:
        gc[slice_box(roi)]+=m
        bc[slice_box(box)]+=1
    rows=[]
    for a,(box,roi,m),S in zip(annotations,pieces,pred):
        t=np.zeros((h,w),bool);t[slice_box(roi)]=m
        other=gc>t
        A=np.zeros((h,w),bool);A[slice_box(box)]=True
        C=A&(bc==1)
        row={k:scores(mask,t,other) for k,mask in zip(METHODS,(A,C,S))}
        rows.append((row,abs(int(t.sum())-a["area"])/a["area"]))
    return rows


def summarize(rows):
    groups=defaultdict(list)
    for group,score in rows:
        groups[group].append(score)
    if not rows:
        raise ValueError("Empty stratum")
    out={}
    for method in METHODS:
        m={k:round(float(np.mean([np.mean([s[method][k] for s in ls]) for ls in groups.values()])),8)
           for k in METRICS}
        for k in ("qualifies","empty","no_target"):
            m[k+"_appearances"]=sum(s[method][k] for _,s in rows)
        m["qualifies_appearance_fraction"]=round(m["qualifies_appearances"]/len(rows),8)
        out[method]=m
    return {"appearances":len(rows),"deployments":len(groups),"methods":out}


def run(annot,metadata,plan_path,photo_receipt,pixels,model_receipt,model_root,timing_path):
    if tuple(map(sha,(annot,metadata,plan_path,photo_receipt,model_receipt)))!=(ANNOT,META,PLAN,PHOTOS_RECEIPT,MODEL_RECEIPT):
        raise ValueError("Source, plan, receipt or model pin changed")
    data=json.loads(annot.read_text())
    images={i["file_name"]:i for i in data["images"]}
    with metadata.open(newline="") as f:
        meta={m["file_name"]:m for m in csv.DictReader(f)}
    if set(images)!=set(meta) or len(images)!=4280 or len(data["annotations"])!=9429:
        raise ValueError("Source inventory changed")
    if len(data["licenses"])!=1 or data["licenses"][0]["url"]!="https://creativecommons.org/licenses/by/4.0/":
        raise ValueError("Source license changed")
    plan=json.loads(plan_path.read_text())
    selected,groups,by_image=selection(data,meta)
    if selected!=plan["selected"]:
        raise ValueError("Non-reproducible selection")
    chosen=[r for r in selected if r["file_name"] is not None]
    receipt=json.loads(photo_receipt.read_text())
    if [r["file_name"] for r in receipt]!=[r["file_name"] for r in chosen]:
        raise ValueError("Receipt inventory unpinned")
    for r in receipt:
        p=pixels/r["file_name"]
        if sha(p)!=r["sha256"] or p.stat().st_size!=r["bytes"]:
            raise ValueError("Image bytes changed")
    verify_receipt(model_receipt,model_root,["config.json","preprocessor_config.json","processor_config.json","README.md","model.safetensors"])
    import os
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    import torch,torchvision,transformers
    from transformers import Sam2Model,Sam2Processor
    if (torch.__version__,torchvision.__version__,transformers.__version__,cv2.__version__)!=("2.6.0+cpu","0.21.0+cpu","4.57.3","4.13.0"):
        raise ValueError("Runtime versions changed")
    torch.set_num_threads(1);torch.set_num_interop_threads(1);cv2.setNumThreads(1)
    t0=time.perf_counter()
    model,info=Sam2Model.from_pretrained(str(model_root),local_files_only=True,use_safetensors=True,output_loading_info=True,trust_remote_code=False)
    if any(info.values()):
        raise ValueError("Model weights not fully mapped")
    model=model.to(device="cpu",dtype=torch.float32).eval()
    proc=Sam2Processor.from_pretrained(str(model_root),local_files_only=True,trust_remote_code=False)
    load_seconds=time.perf_counter()-t0
    cohorts=defaultdict(list);scene_counts=Counter();deviations=[];timings=[]
    for e in chosen:
        name=e["file_name"];im=images[name]
        w,h=im["width"],im["height"]
        if (w,h)!=(1920,1080) or im["license"]!=data["licenses"][0]["id"]:
            raise ValueError("Image dimensions or media license changed")
        anns=by_image[im["id"]]
        if any(a["area"]<=0 for a in anns):
            raise ValueError("Invalid area")
        input_boxes=[[list(bounds(a["bbox"],w,h)) for a in anns]]
        # Source polygons used only after mask inference.
        t0=time.perf_counter()
        with Image.open(pixels/name) as pic:
            img=pic.convert("RGB")
            if img.size!=(w,h):
                raise ValueError("Image decode dimensions changed")
        pre=proc(images=img,input_boxes=input_boxes,return_tensors="pt")
        with torch.inference_mode():
            res=model(**pre,multimask_output=False)
        masks=proc.post_process_masks(res.pred_masks.cpu(),pre["original_sizes"],mask_threshold=0.0)[0]
        if tuple(masks.shape)!=(len(anns),1,h,w) or masks.dtype!=torch.bool:
            raise ValueError("Mask shape/type changed")
        latency=time.perf_counter()-t0
        calculated=compare(anns,masks[:,0].numpy(),w,h)
        scene_counts[e["stratum"]]+=1
        for row,dev in calculated:
            cohorts[e["stratum"]].append((e["deployment"],row));deviations.append(dev)
        timings.append({"stratum":e["stratum"],"objects":len(anns),"pipeline_seconds":round(latency,6)})
        print("Completed planned scene",len(timings),file=sys.stderr,flush=True)
        del res,pre,img,masks
    # No deployment identifiers, source locations or frame paths in public aggregate.
    report={"schema":"finder-ditria-sam2-v1","annotation_sha256":ANNOT,"metadata_sha256":META,
            "private_plan_sha256":PLAN,"private_photo_receipt_sha256":PHOTOS_RECEIPT,"model_receipt_sha256":MODEL_RECEIPT,
            "source_inventory":{"images":len(images),"annotations":len(data["annotations"]),"deployments":len(groups),
             "stored_area_equals_bbox_area":sum(a["area"]==a["bbox"][2]*a["bbox"][3] for a in data["annotations"]),
             "missing_image_license":sum(i["license"]!=data["licenses"][0]["id"] for i in images.values()),
             "split_deployment_counts":dict(Counter("/".join(sorted(s)) for s in groups.values()))},
            "cohorts":{k:{"scenes":scene_counts[k],**summarize(v)} for k,v in sorted(cohorts.items())},
            "raster_area_deviation_median":round(float(np.median(deviations)),8),"raster_area_deviation_max":round(max(deviations),8),
            "raster_area_deviation_gt_05":sum(v>.05 for v in deviations),
            "training_performed":False,"species_accuracy":False,"source_box_prompts":True,
            "independent_detection_test":False,"pre_sam_manual_reference":True,"pretraining_overlap_unknown":True,
            "individual_identity_known":False,"model_parameters":sum(p.numel() for p in model.parameters())}
    timing_path.write_text(json.dumps({"model_load_seconds":round(load_seconds,6),"scenes":timings},indent=2,sort_keys=True)+"\n")
    return report


if __name__=="__main__":
    if len(sys.argv)!=9:
        raise SystemExit("Usage: module annotations metadata plan receipt pixels model_receipt model_root timing")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
