"""Frozen AutoFish technical screen of SAM2 with author boxes, not a detector."""
from collections import defaultdict
import json
from pathlib import Path
import sys
import time

import cv2
import numpy as np
from PIL import Image
from experiments.autofish_crop_contamination import ANNOT,bounds,raster,sha,slice_box
from experiments.autofish_pixel_segmentation import PLAN,RECEIPT,METRICS,selection,scores

SAM_PLAN="3f4a298acb990f27121f5db7139c502dcc9849668cb7e953018fc02d2728ccda"
MODEL_RECEIPT="5536599c8dd61c24976482d7af9876404900e1724c2d6a98055210e01fa64320"
METHOD="S_sam2_box"


def score_masks(annotations,predictions,w,h):
    if predictions.shape!=(len(annotations),h,w) or predictions.dtype!=bool:
        raise ValueError("Unexpected predicted mask shape")
    pieces=[raster(a,w,h) for a in annotations]
    counts=np.zeros((h,w),np.uint8)
    for _,roi,m in pieces:
        counts[slice_box(roi)]+=m
    out=[]
    for a,(_,roi,m),pred in zip(annotations,pieces,predictions):
        target=np.zeros((h,w),bool)
        target[slice_box(roi)]=m
        out.append((a["fish_id"],scores(pred,target,counts>target)))
    return out


def summarize(rows):
    ids=defaultdict(list)
    for group,fish,s in rows:
        ids[(group,fish)].append(s)
    summary={k:round(float(np.mean([np.mean([s[k] for s in ls]) for ls in ids.values()])),8)
             for k in METRICS}
    for k in ("qualifies","empty","no_target"):
        summary[k+"_appearances"]=sum(s[k] for _,_,s in rows)
    summary["abstention_appearances"]=0
    return {"appearances":len(rows),"individuals":len(ids),"groups":len({r[0] for r in rows}),
            "methods":{METHOD:summary}}


def verify_receipt(receipt,root,files):
    rows=json.loads(receipt.read_text())
    if [r["file"] for r in rows]!=files:
        raise ValueError("Receipt inventory changed")
    for r in rows:
        path=root/r["file"]
        if path.stat().st_size!=r["bytes"] or sha(path)!=r["sha256"]:
            raise ValueError("Receipt bytes changed")
    return rows


def run(ann,photo_plan,photo_receipt,pixels,sam_plan,model_receipt,model_root,timing_path):
    if tuple(map(sha,(ann,photo_plan,photo_receipt,sam_plan,model_receipt)))!=(ANNOT,PLAN,RECEIPT,SAM_PLAN,MODEL_RECEIPT):
        raise ValueError("Source or plan pin changed")
    verify_receipt(photo_receipt,pixels,selection())
    verify_receipt(model_receipt,model_root,
                   ["config.json","preprocessor_config.json","processor_config.json","README.md","model.safetensors"])
    # No remote code, no downloads or training; exact local official model.
    import os
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    import torch
    import transformers
    import torchvision
    from transformers import Sam2Model,Sam2Processor
    if (torch.__version__,torchvision.__version__,transformers.__version__,cv2.__version__)!=(
            "2.6.0+cpu","0.21.0+cpu","4.57.3","4.13.0"):
        raise ValueError("Runtime versions changed")
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    cv2.setNumThreads(1)
    load_start=time.perf_counter()
    model,info=Sam2Model.from_pretrained(str(model_root),local_files_only=True,use_safetensors=True,
                                         output_loading_info=True,trust_remote_code=False)
    if any(info.values()):
        raise ValueError("Not all official weights mapped to image model")
    model=model.to(device="cpu",dtype=torch.float32).eval()
    processor=Sam2Processor.from_pretrained(str(model_root),local_files_only=True,trust_remote_code=False)
    model_load=time.perf_counter()-load_start
    d=json.loads(ann.read_text())
    images={i["file_name"]:i for i in d["images"]}
    by_image=defaultdict(list)
    for a in d["annotations"]:
        by_image[a["image_id"]].append(a)
    rows=defaultdict(list)
    timing=[]
    for name in selection():
        i=images[name]
        w,h=i["width"],i["height"]
        annotations=by_image[i["id"]]
        # Input only the boxes and pixels; source polygons materialized for scoring after prediction.
        input_boxes=[[list(bounds(a["bbox"],w,h)) for a in annotations]]
        start=time.perf_counter()
        with Image.open(pixels/name) as im:
            image=im.convert("RGB")
            if image.size!=(w,h):
                raise ValueError("Unexpected image dimensions")
        decode=time.perf_counter()
        inputs=processor(images=image,input_boxes=input_boxes,return_tensors="pt")
        preprocessed=time.perf_counter()
        with torch.inference_mode():
            outputs=model(**inputs,multimask_output=False)
        inferred=time.perf_counter()
        masks=processor.post_process_masks(outputs.pred_masks.cpu(),inputs["original_sizes"],mask_threshold=0.0)[0]
        if tuple(masks.shape)!=(len(annotations),1,h,w) or masks.dtype!=torch.bool:
            raise ValueError(f"Unexpected SAM2 mask shape/type {masks.shape} {masks.dtype}")
        predictions=masks[:,0].numpy()
        postprocessed=time.perf_counter()
        measurements=score_masks(annotations,predictions,w,h)
        cohort="separated" if int(Path(name).stem)<=40 else "touching"
        rows[cohort].extend((i["group"],fish,score) for fish,score in measurements)
        timing.append({"cohort":cohort,"objects":len(annotations),
                       "decode_seconds":round(decode-start,6),"processor_seconds":round(preprocessed-decode,6),
                       "model_seconds":round(inferred-preprocessed,6),"resize_seconds":round(postprocessed-inferred,6),
                       "pipeline_seconds":round(postprocessed-start,6)})
        print(f"Completed {name}",file=sys.stderr,flush=True)
        # Release native masks before next scene.
        del masks,predictions,outputs,inputs,image
    report={"schema":"finder-autofish-sam2-technical-v1","sam_plan_sha256":SAM_PLAN,"source_plan_sha256":PLAN,
            "source_receipt_sha256":RECEIPT,"model_receipt_sha256":MODEL_RECEIPT,"annotation_sha256":ANNOT,
            "cohorts":{k:summarize(v) for k,v in sorted(rows.items())},"scenes":len(timing),
            "model_parameters":sum(p.numel() for p in model.parameters()),"source_box_prompts":True,
            "training_performed":False,"species_accuracy":False,"independent_detection_test":False,
            "independent_segmentation_test":False,"runtime":{"torch":torch.__version__,
            "torchvision":torchvision.__version__,"transformers":transformers.__version__,"opencv":cv2.__version__}}
    try:
        import resource
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss if sys.platform.startswith("linux") else None
    except ImportError:
        peak=None
    timing_path.write_text(json.dumps({"seconds_model_load":round(model_load,6),"scenes":timing,
                                        "peak_rss_linux_kib":peak},indent=2,sort_keys=True)+"\n")
    return report


if __name__=="__main__":
    if len(sys.argv)!=9:
        raise SystemExit("Usage: script annotations photo_plan photo_receipt pixels sam_plan model_receipt model_root timing")
    print(json.dumps(run(*map(Path,sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
