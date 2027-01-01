"""Compare box-conditioned generic fish masks on fixed external reef views."""
import argparse
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import socket
from unittest.mock import patch

import numpy as np
from PIL import Image
from experiments.acanthurus_field_mask_comparison import (
    MobileMask, expand, grabcut, offline, score, ENCODER, DECODER, REVISION,
)
from experiments.acanthurus_controlled_silhouette_replay import mask_ratios

DATASET_REVISION="7adf51d7a4e9e62c0f8913977f17d5fc3a0e38a4"
PLAN="32fefa8c766abfc1cf2e70f576c6718a21552ea6a17af80afa02af12c7097854"
METADATA="e5824f350bc40ecd4762f4d505f265f3984ecbcc8c1ff8890c09af325d25e45a"
SELECTION="53a1d7dcacc59c273a4da7704cff700fb58899164482b55b8068d2edd022c87f"
NAMES=("box_fill","grabcut_fixed","grabcut_expanded","mobilesam_fixed","mobilesam_expanded")


def raw_pin(path,pin,limit=16*1024*1024):
    if path.stat().st_size>limit:raise ValueError("Oversized asset")
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=pin:raise ValueError("Asset checksum changed")
    return data


def canonical_rows(rows):
    if len(rows)!=473 or [r["idx"] for r in rows]!=list(range(473)) or len({r["stem"] for r in rows})!=473:
        raise ValueError("Published split population changed")
    sites=defaultdict(list)
    for r in rows:sites[r["site"]].append(r)
    if len(sites)!=5:raise ValueError("Split site proxy population changed")
    return [row for _,rs in sorted(sites.items()) for row in (rs[:1]+rs[-1:] if len(rs)>1 else rs)]


def choose_instances(native, resized):
    if native.ndim!=2 or resized.ndim!=2:
        raise ValueError("Instance map is not categorical")
    if min(native.min(),resized.min())<0 or max(native.max(),resized.max())>65535:
        raise ValueError("Instance map violates uint16 range")
    ids, counts=np.unique(resized,return_counts=True)
    selected=[(int(i),int(n)) for i,n in zip(ids,counts) if 50000<=i<52000 and n>=64]
    if not selected:return []
    large=min(selected,key=lambda x:(-x[1],x[0]))
    small=min(selected,key=lambda x:(x[1],x[0]))
    return [("large",large[0],large[1])] + ([] if small[0]==large[0] else [("small",small[0],small[1])])


def box_of(mask):
    y,x=np.where(mask)
    if not len(x):raise ValueError("Empty reference")
    return [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]


def box_fill(size,rect):
    w,h=size;x,y,X,Y=rect
    ans=np.zeros((h,w),bool);ans[y:Y,x:X]=True
    return ans


def classic(im,rect):
    if rect==[0,0,*im.size]:
        return None
    return grabcut(im,rect)


def measure(im, ref, sam, emb, scaled):
    rect=box_of(ref); widened=expand(rect,im.size)
    refs=[ref];ratios=[mask_ratios(ref)]
    masks={"box_fill":box_fill(im.size,rect),
           "grabcut_fixed":classic(im,rect),"grabcut_expanded":classic(im,widened),
           "mobilesam_fixed":sam.mask(emb,scaled,im.size,rect),
           "mobilesam_expanded":sam.mask(emb,scaled,im.size,widened)}
    return {k:score(v,refs,ratios) for k,v in masks.items()}


def read_row(folder,row,record):
    if any(record[k]!=row[k] for k in ("idx","stem","site")):
        raise ValueError("Metadata binding changed")
    ims={}
    for name,ext,form in (("image","jpg","JPEG"),("instance_ids","png","PNG")):
        asset=record[name];fn=f'{row["idx"]:03d}-{name}.{ext}'
        if asset["filename"]!=fn:raise ValueError("Filename not canonical")
        raw=raw_pin(folder/"assets"/fn,asset["sha256"])
        if len(raw)!=asset["bytes"]:raise ValueError("Asset byte count changed")
        with Image.open(io.BytesIO(raw)) as src:
            if src.size!=(2048,1024) or src.format!=form or src.mode!=asset["mode"]:
                raise ValueError("Asset type or dimensions changed")
            ims[name]=src.copy()
    image=ims["image"].convert("RGB").resize((960,480),Image.Resampling.LANCZOS)
    native=np.asarray(ims["instance_ids"])
    if native.ndim!=2 or native.dtype!=np.uint16 or any(not (0<=i<=95 or 50000<=i<52000) for i in np.unique(native)):
        raise ValueError("Viewer mask did not preserve uint16 fish instance IDs")
    resized=np.asarray(Image.fromarray(native.astype(np.uint16)).resize(image.size,Image.Resampling.NEAREST))
    return image,native,resized


def summary(results):
    c={}
    for name in NAMES:
        rows=[entry["routes"][name] for entry in results]
        ious=[r["iou_each_reader"][0] if "iou_each_reader" in r else 0.0 for r in rows]
        c[name]={"evaluated":len(rows),"passes":sum(r["pass"] for r in rows),
                 "empty_mask_count":sum("iou_each_reader" not in r for r in rows),
                 "median_iou_empty_as_zero":round(float(np.median(ious)),6) if ious else None}
    return c


def audit(folder, acquisition_sha, weights):
    raw_pin(folder/"plan.json",PLAN)
    rows=json.loads(raw_pin(folder/"metadata-private.json",METADATA))
    selection=json.loads(raw_pin(folder/"selection-private.json",SELECTION))
    if selection!=canonical_rows(rows):raise ValueError("Frozen row selection changed")
    acquired=json.loads(raw_pin(folder/"acquisition-private.json",acquisition_sha))
    if len(acquired)!=len(selection):raise ValueError("Incomplete acquisition")
    results=[];counts=Counter();sites=set()
    with patch.object(socket.socket,"connect",offline),patch.object(socket.socket,"connect_ex",offline),patch.object(socket,"create_connection",offline):
        sam=MobileMask(weights)
        for row,record in zip(selection,acquired):
            im,native,resized=read_row(folder,row,record)
            ids=np.unique(native);ids=ids[(ids>=50000)&(ids<52000)]
            chosen=choose_instances(native,resized)
            counts["native_fish_instances"]+=len(ids)
            counts["uninstanced_semantic_fish_pixels"]+=int(np.count_nonzero(native==25))
            rid,rc=np.unique(resized,return_counts=True)
            counts["resized_eligible_instances"]+=int(np.count_nonzero((rid>=50000)&(rid<52000)&(rc>=64)))
            if not chosen:
                counts["views_without_retained_fish"]+=1;continue
            sites.add(row["site"]);counts["views_with_retained_fish"]+=1
            emb,scaled=sam.embed(im)
            for kind,i,area in chosen:
                ref=resized==i
                if np.count_nonzero(ref)!=area:raise ValueError("Reference mask changed")
                results.append({"size_selection":kind,"area":area,"routes":measure(im,ref,sam,emb,scaled)})
    return {"schema":"finder-coralscapes-conditional-mask-dev-v1","usage":"development_external_generic_not_species",
            "dataset_revision":DATASET_REVISION,"split":"instances/test","published_split_rows":len(rows),
            "selected_views":len(selection),"dataset_split_site_labels":len({r["site"] for r in rows}),
            "evaluated_site_labels":len(sites),"reference_box_oracle":True,
            "native_fish_instances_selected_views":counts["native_fish_instances"],
            "uninstanced_class25_pixels_selected_views":counts["uninstanced_semantic_fish_pixels"],
            "resized_eligible_instances":counts["resized_eligible_instances"],
            "views_with_retained_fish":counts["views_with_retained_fish"],
            "views_without_retained_fish":counts["views_without_retained_fish"],
            "evaluated_instances":len(results),"methods":summary(results),
            "by_size_selection":{k:summary([r for r in results if r["size_selection"]==k]) for k in ("large","small")},
            "selected_mask_area_px_range":[min(r["area"] for r in results),max(r["area"] for r in results)] if results else None,
            "independence_certified":False,"training_performed":False,"scientific_species_validation":False,
            "inference_eligible":False,"status":"abstain","identified_taxon":None,"confidence":None,
            "supported_taxonomic_rank":None,"plan_sha256":PLAN,"metadata_sha256":METADATA,
            "selection_sha256":SELECTION,"acquisition_sha256":acquisition_sha,
            "mobilesam_revision":REVISION,"encoder_sha256":ENCODER,"decoder_sha256":DECODER}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",required=True,type=Path)
    p.add_argument("--acquisition-sha256",required=True)
    p.add_argument("--weights-folder",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.private_folder,a.acquisition_sha256,a.weights_folder),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
