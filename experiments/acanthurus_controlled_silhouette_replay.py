"""Replay two previously reviewed controlled Acanthurus views; no taxon inference."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile
from fractions import Fraction

import numpy as np
from PIL import Image, ImageOps, ImageDraw
from scipy import ndimage as ndi
from finder_audit.silhouette_measurement import ratios
from finder_audit import source_photo_rights_hold as holds

ARCHIVES = {
    "Finder-Acanthurus-bank16-snapshot-metadata.zip": "258bb999a022bb0860f68565fadf6d66f504e452852476c652df9e65d36c5c60",
    "Finder-Acanthurus-bank16-snapshot-1.zip": "e6aa5c08b9403406862c08e4eb6b08e8e71c881a84c6e1896a49f056b612bbb8",
    "Finder-Acanthurus-bank16-snapshot-2.zip": "46e9458bfeb652186d3aedaaede984262afad4ce8d84312c9d131c370ec3fcd2",
}
REG = "registry16.json"
REG_PIN = "4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6"
HOLD_PIN = "31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839"
PROTOCOL_PIN = "e73eaffb1620b4894ecdacc4548e7072cdef048d234efa035c123559ff4bc544"
THRESHOLDS = (20, 35, 50)
PRIMARY = 35
WIDTH = 960
USAGE = "development_only_not_independent"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def load_previews(folder, selection):
    """Recover exactly the pre-specified non-held controlled declarations."""
    archives = {}
    try:
        for name, pin in ARCHIVES.items():
            path = folder / name
            if digest(path.read_bytes()) != pin:
                raise ValueError("Archive digest mismatch")
            archives[name] = ZipFile(path)
        meta = archives[next(iter(ARCHIVES))]
        reg_raw=meta.read(REG)
        hold_raw=meta.read("rights-hold-registry16.json")
        if digest(reg_raw)!=REG_PIN or digest(hold_raw)!=HOLD_PIN:
            raise ValueError("Registry or hold changed")
        registry = json.loads(reg_raw)
        restore = json.loads(meta.read("restore-snapshot.json"))
        rows = registry["rows"]
        held=holds.read_holds(hold_raw,REG_PIN,rows)
        held_ids=holds.linked_digital_tokens(rows,held)
        if len(rows) != 85 or len(held_ids) != 1:
            raise ValueError("Bank changed")
        selected = sorted((r for r in rows if r["modality"] == "controlled_fresh"
                           and r["record_id"] not in held_ids),
                          key=lambda r: r["sha256"])
        if len(selected) != 2 or len(selection) != 2:
            raise ValueError("Selected population changed")
        entries = {x["file"]: x for x in restore["originals"]}
        previews = {}
        for i,(row, declaration) in enumerate(zip(selected,selection), 1):
            key = f"Q{i:02d}"
            if (row["rights_state"] != "verified_declared"
                    or registry["audit"][row["record_id"]]["state"] != "dev_visual_reviewed"
                    or declaration["anonymous"] != key
                    or declaration["source_sha256"] != row["sha256"]):
                raise ValueError("Declaration changed")
            spec=entries[row["file"]]
            raw=archives[spec["archive"]].read(spec["entry"])
            if digest(raw) != row["sha256"] or len(raw) != row["bytes"]:
                raise ValueError("Original changed")
            with Image.open(io.BytesIO(raw)) as photo:
                img = ImageOps.exif_transpose(photo).convert("RGB")
            w,h = img.size
            img = img.resize((WIDTH,round(h*WIDTH/w)),Image.Resampling.LANCZOS)
            temp = io.BytesIO(); img.save(temp,format="PNG")
            if (img.size != (declaration["width"],declaration["height"])
                    or digest(temp.getvalue()) != declaration["preview_sha256"]):
                raise ValueError("Preview changed")
            previews[key] = img
        return previews
    finally:
        for opened in archives.values():
            opened.close()


def polygon_mask(size, points):
    w,h=size
    if (not isinstance(points,list) or not 30 <= len(points) <= 70
            or any(not isinstance(p,list) or len(p) != 2
                   or any(type(x) != int for x in p)
                   or not (0 <= p[0] < w and 0 <= p[1] < h) for p in points)):
        raise ValueError("Malformed whole-fish polygon")
    canvas = Image.new("1",size)
    ImageDraw.Draw(canvas).polygon([tuple(p) for p in points],fill=1)
    return np.asarray(canvas,dtype=bool)


def component_mask(im, route, threshold):
    rgb=np.asarray(im,dtype=np.int16)
    h,w,_=rgb.shape
    if route == "white":
        ref=np.full(3,255,dtype=np.int16)
    elif route == "border_median":
        py=max(1,h//20);px=max(1,w//20)
        border=np.ones((h,w),dtype=bool);border[py:h-py,px:w-px]=False
        ref=np.median(rgb[border],axis=0)
    else:
        raise ValueError("Unknown route")
    raw=np.max(np.abs(rgb-ref),axis=2)>threshold
    labels,n=ndi.label(raw,structure=np.ones((3,3),dtype=bool))
    if n == 0:
        return None
    counts=np.bincount(labels.ravel())
    counts[0]=0
    return ndi.binary_fill_holes(labels==np.argmax(counts))


def mask_ratios(mask):
    y,x=np.nonzero(mask)
    if len(x)==0:
        raise ValueError("Empty silhouette")
    area=len(x);w=int(x.max()-x.min()+1);h=int(y.max()-y.min()+1)
    return ratios(area,w,h)


def iou(a,b):
    union=int(np.count_nonzero(a|b))
    if union <= 0:
        raise ValueError("Empty union")
    return Fraction(int(np.count_nonzero(a&b)),union)


def disagreement(a,b):
    return abs(a-b)/min(a,b)


def describe(m):
    return {k:round(float(x),6) for k,x in m.items()}


def evaluate(previews, readings):
    if (len(readings)!=2 or any(set(r)!=set(previews) for r in readings)):
        raise ValueError("Two complete reader maps required")
    out=[]
    for key,im in previews.items():
        row=[r[key] for r in readings]
        if any(set(x)!={"visibility","marker_near_overlap","reason","polygon"}
               or x["visibility"] not in ("complete","indeterminate","incomplete")
               or (type(x["marker_near_overlap"]) is not bool and x["marker_near_overlap"]!="uncertain")
               or not isinstance(x["reason"],str) for x in row):
            raise ValueError("Malformed reader declarations")
        if any(x["visibility"]!="complete" or x["marker_near_overlap"] is not False for x in row):
            out.append({"manual_gate":False,"reason":"outline_or_marker_unusable",
                        "automatic_run":False})
            continue
        masks=[polygon_mask(im.size,x["polygon"]) for x in row]
        mr=[mask_ratios(x) for x in masks]
        miou=iou(*masks)
        maspect=disagreement(*(x["horizontal_vertical_aspect"] for x in mr))
        if miou < Fraction(85,100) or maspect > Fraction(5,100):
            out.append({"manual_gate":False,"reason":"reader_disagreement",
                        "manual_iou":round(float(miou),6),
                        "relative_aspect_disagreement":round(float(maspect),6),
                        "automatic_run":False})
            continue
        scores={}
        for route in ("white","border_median"):
            rows={}
            for threshold in THRESHOLDS:
                a=component_mask(im,route,threshold)
                if a is None:
                    rows[str(threshold)]={"pass":False,"reason":"no_foreground"};continue
                ar=mask_ratios(a)
                ious=[iou(a,m) for m in masks]
                da=[disagreement(ar["horizontal_vertical_aspect"],m["horizontal_vertical_aspect"]) for m in mr]
                rows[str(threshold)]={
                    "mask_iou_each_reader":[round(float(x),6) for x in ious],
                    "relative_aspect_disagreement_each_reader":[round(float(x),6) for x in da],
                    "computed_apparent_shape":describe(ar),
                    "pass": min(ious)>=Fraction(85,100) and max(da)<=Fraction(5,100),
                }
            scores[route]=rows
        out.append({"manual_gate":True,"manual_iou":round(float(miou),6),
                    "relative_aspect_disagreement":round(float(maspect),6),
                    "reader_apparent_shape":[describe(m) for m in mr],
                    "automatic_run":True,"routes":scores})
    # No source identifier or association to nominal taxon in this aggregate.
    return {"schema":"finder-controlled-silhouette-replay-dev-v1","usage":USAGE,
            "status":"abstain","identified_taxon":None,"supported_taxonomic_rank":None,
            "confidence":None,"model_eligible":False,"inference_eligible":False,
            "training_performed":False,"scientific_validation":False,
            "independence_certified":False,"anatomy_verified":False,
            "source_groups_certified":False,"reader_status":"externally_declared_not_authenticated",
            "marker_clearance_declared_only":True,
            "same_publication_campaign":True,"controlled_fresh_views":len(out),
            "manual_pass":sum(x["manual_gate"] for x in out),
            "primary_pass":{route:sum(x.get("routes",{}).get(route,{}).get(str(PRIMARY),{}).get("pass",False)
                                       for x in out) for route in ("white","border_median")},
            "cases":out}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",required=True,type=Path)
    p.add_argument("--selection-sha256",required=True)
    p.add_argument("--readings-sha256",required=True)
    a=p.parse_args()
    folder=a.private_folder
    if digest((folder/"protocol.json").read_bytes()) != PROTOCOL_PIN:
        raise ValueError("Frozen protocol changed")
    sr=(folder/"selection-private.json").read_bytes()
    rr=(folder/"readings-private.json").read_bytes()
    if digest(sr)!=a.selection_sha256 or digest(rr)!=a.readings_sha256:
        raise ValueError("Private experiment declarations changed")
    previews=load_previews(folder,json.loads(sr))
    result=evaluate(previews,json.loads(rr))
    result.update({"protocol_sha256":PROTOCOL_PIN,"selection_sha256":a.selection_sha256,
                   "readings_sha256":a.readings_sha256})
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=="__main__":
    main()
