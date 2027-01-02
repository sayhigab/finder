"""Retrospective generic fish detection on the frozen AFSC stress subset."""
import argparse
from collections import Counter,defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import time

import numpy as np
from PIL import Image
import afsc_trawl_stress_acquire as stress

PLAN="fc19f88088acbc95d8fb7f5b17660cd9a3c33bebd21d7fed96acb11ee042fce8"
GRAPH="ca34a78b2ad2454316ebe9eb09e664e145316a4b4c67034d7e5fdc5def32a250"
GRAPH_BYTES=28106575
SCREEN="1db7669b7102187451dbc619b158fc68ce036a9621668c044b283f1b81097cff"
MEDIA="e322a06836bfbdc7ff90b81bff55e8f6a869d2976f2bdaff73b78ecf8affaf4a"
CUT=np.float32(.2)
NMS=.45


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def geometry(w,h):
    if type(w) is not int or type(h) is not int or min(w,h)<=0:
        raise ValueError("Invalid original dimensions")
    scale=min(640/w,640/h)
    nw=max(1,min(640,math.floor(w*scale+.5)))
    nh=max(1,min(640,math.floor(h*scale+.5)))
    return scale,nw,nh,(640-nw)//2,(640-nh)//2


def letterbox(rgb):
    import cv2
    a=np.asarray(rgb,dtype=np.uint8)
    if a.ndim!=3 or a.shape[2]!=3:
        raise ValueError("Expected RGB")
    h,w=a.shape[:2]
    scale,nw,nh,px,py=geometry(w,h)
    resized=cv2.resize(a,(nw,nh),interpolation=cv2.INTER_LINEAR)
    canvas=np.full((640,640,3),114,dtype=np.uint8)
    canvas[py:py+nh,px:px+nw]=resized
    data=np.ascontiguousarray(canvas.transpose(2,0,1)[None].astype(np.float32)/255)
    return data,(w,h,scale,px,py)


def intersection_over_union(a,b):
    x1=max(a[0],b[0]);y1=max(a[1],b[1]);x2=min(a[2],b[2]);y2=min(a[3],b[3])
    inter=max(0.,x2-x1)*max(0.,y2-y1)
    area_a=max(0.,a[2]-a[0])*max(0.,a[3]-a[1])
    area_b=max(0.,b[2]-b[0])*max(0.,b[3]-b[1])
    union=area_a+area_b-inter
    return inter/union if union>0 else 0.


def postprocess(raw,meta):
    pred=np.asarray(raw,dtype=np.float32)
    if pred.shape!=(1,25200,6) or not np.isfinite(pred).all():
        raise ValueError("Unexpected ONNX output")
    rows=pred[0]
    if np.any(rows[:,2:4]<=0) or np.any(rows[:,4:]<0) or np.any(rows[:,4:]>1):
        raise ValueError("Invalid head geometry or probabilities")
    probs=rows[:,4]*rows[:,5]
    rawmax=float(probs.max())
    w,h,scale,px,py=meta
    candidates=[]
    padding_only=0
    for i in np.flatnonzero(probs>=CUT):
        cx,cy,bw,bh=map(float,rows[i,:4])
        x1,y1,x2,y2=cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2
        # Match the documented Sparrow continuous content intersection.
        if max(x1,0.,px)>=min(x2,640.,px+w*scale) or max(y1,0.,py)>=min(y2,640.,py+h*scale):
            padding_only+=1
            continue
        box=(max(0.,min(w,(x1-px)/scale)),max(0.,min(h,(y1-py)/scale)),
             max(0.,min(w,(x2-px)/scale)),max(0.,min(h,(y2-py)/scale)))
        if box[0]>=box[2] or box[1]>=box[3]:
            raise ValueError("Degenerate content box")
        candidates.append((float(probs[i]),int(i),box))
    kept=[]
    for score,index,box in sorted(candidates,key=lambda x:(-x[0],x[1])):
        if not any(intersection_over_union(box,d[2])>=NMS for d in kept):
            kept.append((score,index,box))
    return rawmax,kept,padding_only


def metrics(labels,predictions):
    if len(labels)!=len(predictions) or set(labels)!={0,1}:
        raise ValueError("Both classes required")
    tp=sum(y==1 and p for y,p in zip(labels,predictions))
    tn=sum(y==0 and not p for y,p in zip(labels,predictions))
    fp=sum(y==0 and p for y,p in zip(labels,predictions))
    fn=sum(y==1 and not p for y,p in zip(labels,predictions))
    return {"tp":tp,"tn":tn,"fp":fp,"fn":fn,"balanced_accuracy":.5*(tp/(tp+fn)+tn/(tn+fp))}


def summarize(rows,scores,predictions):
    groups=defaultdict(list);pairs=defaultdict(dict)
    for j,r in enumerate(rows):
        groups[tuple(r["group"][:2])].append(j)
        pair=pairs[tuple(r["group"])]
        if r["label"] in pair:
            raise ValueError("Duplicate label in pair")
        pair[r["label"]]=scores[j]
    per_tow=sorted((metrics([rows[i]["label"] for i in ids],[predictions[i] for i in ids]) for ids in groups.values()),
                   key=lambda d:(d["tp"]+d["fn"],d["tp"],d["tn"]))
    order=Counter({"fish_higher":0,"empty_higher":0,"tied":0})
    for pair in pairs.values():
        if set(pair)!={0,1}:
            raise ValueError("Incomplete pair")
        delta=pair[1]-pair[0]
        order["fish_higher" if delta>0 else "empty_higher" if delta<0 else "tied"]+=1
    return {"all":metrics([r["label"] for r in rows],predictions),
            "anonymous_tows":per_tow,"macro_tow_balanced_accuracy":statistics.mean(r["balanced_accuracy"] for r in per_tow),
            "raw_max_paired_order":dict(order)}


def localization(kept,boxes):
    gt=[(x,y,x+w,y+h) for x,y,w,h in boxes]
    if not gt:
        raise ValueError("Positive frame has no GT box")
    if not kept:
        return {"top_center":False,"top_iou50":False,"any_iou50":False}
    top=kept[0][2]
    center=((top[0]+top[2])/2,(top[1]+top[3])/2)
    return {"top_center":any(g[0]<=center[0]<=g[2] and g[1]<=center[1]<=g[3] for g in gt),
            "top_iou50":any(intersection_over_union(top,g)>=.5 for g in gt),
            "any_iou50":any(intersection_over_union(d[2],g)>=.5 for d in kept for g in gt)}


def build_session(graph):
    import onnx
    import onnxruntime as ort
    raw=graph.read_bytes()
    if len(raw)!=GRAPH_BYTES or digest(raw)!=GRAPH:
        raise ValueError("Graph pin changed")
    model=onnx.load_model_from_string(raw)
    if ([(o.domain,o.version) for o in model.opset_import]!=[("",17)] or
        any(t.data_location==onnx.TensorProto.EXTERNAL for t in model.graph.initializer) or
        any(n.domain not in ("","ai.onnx") for n in model.graph.node)):
        raise ValueError("Unexpected graph domain, opset or external data")
    onnx.checker.check_model(model)
    option=ort.SessionOptions()
    option.intra_op_num_threads=2;option.inter_op_num_threads=1
    options=ort.InferenceSession(raw,sess_options=option,providers=["CPUExecutionProvider"])
    ins=options.get_inputs();outs=options.get_outputs()
    if (len(ins)!=1 or ins[0].name!="images" or ins[0].shape!=[1,3,640,640] or ins[0].type!="tensor(float)" or
        len(outs)!=1 or outs[0].name!="pred" or outs[0].shape!=[1,25200,6] or outs[0].type!="tensor(float)"):
        raise ValueError("Unexpected graph signature")
    return options


def run(plan,root,graph):
    import onnxruntime as ort
    import cv2
    if digest(plan.read_bytes())!=PLAN:
        raise ValueError("Plan changed")
    options=build_session(graph)
    screen=(root/"screen.json").read_bytes();media=(root/"media.json").read_bytes()
    if digest(screen)!=SCREEN or digest(media)!=MEDIA:
        raise ValueError("Frozen AFSC media receipts changed")
    rows,pins=stress.inputs(root)
    manifest=json.loads(media)["rows"]
    scr=json.loads(screen)
    ords=scr["retained_ordinals"]
    if scr["media_sha256"]!=MEDIA or len(ords)!=14 or sorted(set(ords))!=ords:
        raise ValueError("Unexpected selected AFSC support")
    selected=[rows[i] for i in ords]
    scores=[];predictions=[];loc=Counter({"positive_images":0,"top_center":0,"top_iou50":0,"any_iou50":0})
    padding=0;times=[];counts=Counter()
    for i,row in zip(ords,selected):
        path=root/f"{i:03d}.png"
        if path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe private AFSC input")
        raw=path.read_bytes()
        if stress.check(raw,row,pins[i])!=manifest[i]["sha256"]:
            raise ValueError("AFSC original changed")
        start=time.perf_counter()
        with Image.open(io.BytesIO(raw)) as im:
            image=im.convert("RGB")
            data,meta=letterbox(image)
        output=options.run(["pred"],{"images":data})[0]
        score,boxes,rejected=postprocess(output,meta)
        times.append(time.perf_counter()-start)
        scores.append(score);predictions.append(bool(boxes));padding+=rejected
        counts["positive_image_detections" if row["label"] else "negative_image_detections"]+=len(boxes)
        if row["label"]:
            loc["positive_images"]+=1
            loc.update({k:int(v) for k,v in localization(boxes,row["boxes"]).items()})
    return {"schema":"finder-afsc-megafish-retrospective-v1","plan_sha256":PLAN,"model_sha256":GRAPH,
            "screen_sha256":SCREEN,"images":14,"pairs":7,
            "tow_proxies":len({tuple(r["group"][:2]) for r in selected}),
            "confidence_threshold":float(CUT),"nms_iou":NMS,"runtime":{"onnxruntime":ort.__version__,"opencv":cv2.__version__,"threads":2},
            "metrics":summarize(selected,scores,predictions),"localization":dict(loc),
            "detection_counts":dict(counts),"padding_only_candidates":padding,
            "median_seconds":statistics.median(times),"first_image_seconds":times[0],
            "afsc_fit_or_tune":False,"previously_evaluated_cohort":True,
            "training_overlap_unverified":True,"independence_certified":False,
            "production_gate":False,"scientific_validation":False,"species_validation":False,
            "brazilian_independent_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("root",type=Path);p.add_argument("graph",type=Path)
    a=p.parse_args();print(json.dumps(run(a.plan,a.root,a.graph),indent=2,sort_keys=True,allow_nan=False))
