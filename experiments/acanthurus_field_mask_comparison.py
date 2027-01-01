"""Compare box-conditioned masks on frozen batches of previously exposed field previews."""
import argparse
from contextlib import ExitStack
from fractions import Fraction
import io
import json
import socket
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps
from scipy import ndimage as ndi
from experiments.acanthurus_controlled_silhouette_replay import (
    ARCHIVES, digest, component_mask, polygon_mask, mask_ratios,
    disagreement, iou, PRIMARY, WIDTH, USAGE)
from experiments.acanthurus_field_silhouette_containment_replay import REG,HOLD,BOX
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as holds

PLAN="78d45453dd14f10f2a85d2176ed27afb6283b83b5603e741c4c9596fbd338a09"
MODEL_PLAN="df247c04e8a9e60126706967101200aa3b1f0681075f622e05d5a708db8ac112"
REMAINDER_PLAN="095c6b482bf76540ddeef02332cbc456a412c7930687af449280f79420519630"
FIRST_SELECTION="688338ddebb68c7e6047fc01a360bde0affc1832618c079867dc28d9eb48eec8"
ENCODER="69e5ab89f4aa8b10350e147dc33f3b280b6dcac1c9791cf315b818ecf2c984a3"
DECODER="6d0602745ee8f93e8c57d9f660d824fbfec1cfd600b9ee8a060638e076feb266"
REVISION="4d1aa89869b3e82cd7e60b0cee1725ce78d84a55"


def choose_field_rows(candidates, remainder=False):
    """Freeze class-minimum wave one or *all* unused eligible wave two."""
    if set(candidates)!=s.LABELS or any(not rs for rs in candidates.values()):
        raise ValueError("Fixed nominal selection scope changed")
    first=sorted((min(rs,key=lambda r:r["sha256"]) for rs in candidates.values()),
                 key=lambda r:r["sha256"])
    if not remainder:
        return first
    prior={r["sha256"] for r in first}
    remaining=sorted((r for rs in candidates.values() for r in rs
                      if r["sha256"] not in prior),key=lambda r:r["sha256"])
    if len(remaining)!=4 or len({r["sha256"] for r in remaining})!=4:
        raise ValueError("Fixed remaining eligible population changed")
    return remaining


def load_field(folder, selection, *, remainder=False):
    with ExitStack() as stack:
        archives={}
        for name,pin in ARCHIVES.items():
            p=folder/name
            if digest(p.read_bytes())!=pin:
                raise ValueError("Bank archive changed")
            archives[name]=stack.enter_context(ZipFile(p))
        z=archives[next(iter(ARCHIVES))]
        def read(name,pin):
            raw=z.read(name)
            if digest(raw)!=pin:
                raise ValueError("Metadata changed")
            return raw
        reg=json.loads(read("registry16.json",REG))
        rows=reg["rows"]
        hold=holds.read_holds(read("rights-hold-registry16.json",HOLD),REG,rows)
        linked=holds.linked_digital_tokens(rows,hold)
        eligible={r["record_id"]:r for r in rows if r["record_id"] not in linked
                  and r["modality"] in s.MODALITIES and r["taxon"]["rank"]=="species"
                  and r["taxon"]["name"] in s.LABELS
                  and reg["audit"][r["record_id"]]["state"] in s.STATES}
        raw=read("boxes-rights-hold-registry16.json",BOX)
        boxes=s.boxes_manifest(raw,REG,eligible)
        holds.require_all_linked_gallery_held(rows,hold,set(boxes))
        if len(rows)!=85 or len(linked)!=1 or len(boxes)!=14:
            raise ValueError("Bank scope changed")
        candidates={}
        for b in json.loads(raw)["rows"]:
            r=eligible[b["record_id"]]
            if (r["modality"]=="natural_underwater" and all(
                    q["pose"]=="lateral" and q["visible_label_or_marker"] is False
                    for q in b["readings"])):
                candidates.setdefault(r["taxon"]["name"],[]).append(r)
        if len(selection)!=4:
            raise ValueError("Fixed selection count changed")
        chosen=choose_field_rows(candidates,remainder)
        if remainder:
            raw_first=(folder/"field-segmentation-selection-private.json").read_bytes()
            if digest(raw_first)!=FIRST_SELECTION:
                raise ValueError("First selection changed")
            first=json.loads(raw_first)
            if [r["sha256"] for r in choose_field_rows(candidates)]!=[
                    d["original_sha256"] for d in first]:
                raise ValueError("First selection no longer canonical")
        entries={x["file"]:x for x in json.loads(z.read("restore-snapshot.json"))["originals"]}
        previews={}
        for i,(r,d) in enumerate(zip(chosen,selection),5 if remainder else 1):
            key=f"Q{i:02d}";sp=entries[r["file"]]
            raw=archives[sp["archive"]].read(sp["entry"])
            if digest(raw)!=r["sha256"] or len(raw)!=r["bytes"]:
                raise ValueError("Original changed")
            with Image.open(io.BytesIO(raw)) as src:
                im=ImageOps.exif_transpose(src).convert("RGB")
            w,h=im.size
            if w>WIDTH: im=im.resize((WIDTH,round(h*WIDTH/w)),Image.Resampling.LANCZOS)
            w,h=im.size
            x0,y0,x1,y1=boxes[r["record_id"]]
            rect=[x0*w//1000,y0*h//1000,(x1*w+999)//1000,(y1*h+999)//1000]
            tmp=io.BytesIO();im.save(tmp,format="PNG")
            want={"anonymous":key,"original_sha256":r["sha256"],"preview_sha256":digest(tmp.getvalue()),
                  "width":w,"height":h,"rect":rect}
            if d!=want:
                raise ValueError("Selected preview or prompt changed")
            previews[key]=(im,rect)
        return previews


def expand(rect,size):
    x,y,X,Y=rect;w,h=size
    dx=((X-x)+19)//20;dy=((Y-y)+19)//20
    return [max(0,x-dx),max(0,y-dy),min(w,X+dx),min(h,Y+dy)]


def largest(mask):
    labels,n=ndi.label(mask,structure=np.ones((3,3),dtype=bool))
    if not n:return None
    counts=np.bincount(labels.ravel());counts[0]=0
    return ndi.binary_fill_holes(labels==np.argmax(counts))


def grabcut(im,rect):
    import cv2
    x,y,X,Y=rect
    cv2.setNumThreads(1)
    cv2.setRNGSeed(1701)
    rgb=np.asarray(im,dtype=np.uint8)
    bgr=rgb[:,:,::-1].copy()
    mask=np.zeros(rgb.shape[:2],dtype=np.uint8)
    bg=np.zeros((1,65),np.float64);fg=np.zeros((1,65),np.float64)
    cv2.grabCut(bgr,mask,(x,y,X-x,Y-y),bg,fg,5,cv2.GC_INIT_WITH_RECT)
    return largest((mask==cv2.GC_FGD)|(mask==cv2.GC_PR_FGD))


class MobileMask:
    """Pinned ONNX conversion, independently implemented box-only interface."""
    def __init__(self,folder):
        import onnxruntime as ort
        options=ort.SessionOptions()
        options.intra_op_num_threads=1;options.inter_op_num_threads=1
        self.sessions={}
        for name,pin in (("encoder",ENCODER),("decoder",DECODER)):
            b=(folder/f"{name}.onnx").read_bytes()
            if digest(b)!=pin:raise ValueError("ONNX digest mismatch")
            q=ort.InferenceSession(b,options,providers=["CPUExecutionProvider"])
            if q.get_providers()!=["CPUExecutionProvider"]:
                raise ValueError("CPU provider required")
            self.sessions[name]=q

    def embed(self,im):
        w,h=im.size;scale=1024/max(w,h)
        nw,nh=int(w*scale+.5),int(h*scale+.5)
        v=np.asarray(im.resize((nw,nh),Image.Resampling.BILINEAR),dtype=np.float32)
        v=(v-np.array((123.675,116.28,103.53),np.float32))/np.array((58.395,57.12,57.375),np.float32)
        arr=np.zeros((1,3,1024,1024),dtype=np.float32)
        arr[0,:,:nh,:nw]=v.transpose(2,0,1)
        e=self.sessions["encoder"].run(["image_embeddings"],{"image":arr})[0]
        if e.shape!=(1,256,64,64) or not np.isfinite(e).all():
            raise ValueError("Unexpected encoder output")
        return e,(nw,nh)

    def mask(self,emb,scaled,size,rect):
        nw,nh=scaled;w,h=size
        xy=np.array(rect,np.float32).reshape(1,2,2)
        xy*=np.array((nw/w,nh/h),np.float32)
        out=self.sessions["decoder"].run(["masks"],{
            "image_embeddings":emb,
            "point_coords":xy,
            "point_labels":np.array([[2,3]],np.float32),
            "mask_input":np.zeros((1,1,256,256),np.float32),
            "has_mask_input":np.zeros(1,np.float32),
            "orig_im_size":np.array((h,w),np.float32),
        })[0]
        if out.shape!=(1,4,h,w) or not np.isfinite(out).all():
            raise ValueError("Unexpected decoder output")
        return largest(out[0,0]>0)


def score(mask,refs,ratios):
    if mask is None:
        return {"pass":False,"reason":"empty_mask"}
    ar=mask_ratios(mask)
    values=[iou(mask,m) for m in refs]
    delta=[disagreement(ar["horizontal_vertical_aspect"],r["horizontal_vertical_aspect"]) for r in ratios]
    return {"iou_each_reader":[round(float(x),6) for x in values],
            "relative_aspect_difference_each_reader":[round(float(x),6) for x in delta],
            "pass":min(values)>=Fraction(85,100) and max(delta)<=Fraction(5,100)}


def evaluate(previews,readings,sam=None):
    if len(readings)!=2 or any(set(r)!=set(previews) for r in readings):
        raise ValueError("Two complete reader maps required")
    cases=[]
    for key,(im,rect) in previews.items():
        row=[r[key] for r in readings]
        if any(x["visibility"]!="complete" or x["marker_near_overlap"] is not False for x in row):
            cases.append({"manual_gate":False,"reason":"outline_or_marker_unusable","algorithms_run":False})
            continue
        refs=[polygon_mask(im.size,x["polygon"]) for x in row]
        measurements=[mask_ratios(m) for m in refs]
        agreement=iou(*refs)
        aspect=disagreement(*(r["horizontal_vertical_aspect"] for r in measurements))
        item={"manual_gate":agreement>=Fraction(85,100) and aspect<=Fraction(5,100),
              "manual_iou":round(float(agreement),6),"manual_aspect_difference":round(float(aspect),6)}
        if not item["manual_gate"]:
            cases.append({**item,"reason":"reader_disagreement","algorithms_run":False});continue
        expanded=expand(rect,im.size)
        masks={"white":component_mask(im,"white",PRIMARY),
               "border_median":component_mask(im,"border_median",PRIMARY),
               "grabcut_fixed":grabcut(im,rect),
               "grabcut_expanded":grabcut(im,expanded)}
        if sam is not None:
            emb,scaled=sam.embed(im)
            masks.update({"mobilesam_fixed":sam.mask(emb,scaled,im.size,rect),
                          "mobilesam_expanded":sam.mask(emb,scaled,im.size,expanded)})
        cases.append({**item,"algorithms_run":True,"routes":{k:score(v,refs,measurements) for k,v in masks.items()}})
    names=("white","border_median","grabcut_fixed","grabcut_expanded")+(("mobilesam_fixed","mobilesam_expanded") if sam is not None else ())
    return {"schema":"finder-field-mask-comparison-dev-v1","usage":USAGE,
            "status":"abstain","identified_taxon":None,"supported_taxonomic_rank":None,
            "confidence":None,"model_eligible":False,"inference_eligible":False,
            "training_performed":False,"scientific_validation":False,"independence_certified":False,
            "anatomy_verified":False,"marker_clearance_declared_only":True,
            "field_views":len(cases),"manual_gate_pass":sum(c["manual_gate"] for c in cases),
            "evaluated_cases":sum(c["algorithms_run"] for c in cases),
            "pass_counts":{name:sum(c.get("routes",{}).get(name,{}).get("pass",False) for c in cases) for name in names},
            "mobilesam_used":sam is not None,"field_shape_descriptors_emitted":0,"cases":cases}


def offline(*args,**kwargs):
    raise RuntimeError("Network disabled during mask inference")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",required=True,type=Path)
    p.add_argument("--selection-sha256",required=True)
    p.add_argument("--readings-sha256",required=True)
    p.add_argument("--mobilesam",action="store_true")
    p.add_argument("--remainder",action="store_true",help="All four remaining eligible views; no tuning")
    a=p.parse_args();folder=a.private_folder
    if digest((folder/"field-segmentation-plan.json").read_bytes())!=PLAN:
        raise ValueError("Plan changed")
    if a.remainder:
        if digest((folder/"field-wave2-plan.json").read_bytes())!=REMAINDER_PLAN:
            raise ValueError("Remainder plan changed")
        selected=(folder/"field-wave2-selection-private.json").read_bytes()
        read=(folder/"field-wave2-readings-private.json").read_bytes()
    else:
        selected=(folder/"field-segmentation-selection-private.json").read_bytes()
        read=(folder/"field-segmentation-readings-private.json").read_bytes()
    if digest(selected)!=a.selection_sha256 or digest(read)!=a.readings_sha256:
        raise ValueError("Private selection or reading changed")
    previews=load_field(folder,json.loads(selected),remainder=a.remainder)
    with patch.object(socket.socket,"connect",offline), patch.object(socket.socket,"connect_ex",offline), \
            patch.object(socket,"create_connection",offline):
        if a.mobilesam:
            if digest((folder/"mobilesam-plan-addendum.json").read_bytes())!=MODEL_PLAN:
                raise ValueError("Model addendum changed")
            sam=MobileMask(folder/"mobilesam-weights")
        else:sam=None
        result=evaluate(previews,json.loads(read),sam)
    result.update({"protocol_sha256":PLAN,"selection_sha256":a.selection_sha256,
                   "readings_sha256":a.readings_sha256})
    if a.remainder:
        result.update({"remainder_plan_sha256":REMAINDER_PLAN,"first_selection_sha256":FIRST_SELECTION})
    if a.mobilesam:
        result.update({"mobilesam_plan_sha256":MODEL_PLAN,"mobilesam_revision":REVISION,
                       "encoder_sha256":ENCODER,"decoder_sha256":DECODER})
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
