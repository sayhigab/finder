"""Frozen NOAA development heads versus external AFSC, no fit on AFSC or held."""
import argparse
import binascii
from collections import Counter, defaultdict
import io
import json
from pathlib import Path
import posixpath
import statistics
import time

import numpy as np
from PIL import Image
from finder_audit.source_photo_dino_onnx import DinoOnnxEncoder, GRAPH_SHA256
from finder_audit import naso_field_head as h
import noaa_presence_metadata as meta
import noaa_presence_v2_acquire as v2
import noaa_presence_acquire as acq
import noaa_presence_probe as probe
import noaa_presence_patch_dev as patch
import noaa_presence_tiled_dev as tiled
import afsc_trawl_stress_acquire as stress
from afsc_trawl_stress_select import PLAN, canon, digest, private_write

SCREEN = "1db7669b7102187451dbc619b158fc68ce036a9621668c044b283f1b81097cff"
CLS_CUT = -0.015574423971417659
TILE_CUT = 0.9585979146028574
TOL = 1e-6


def reconstruct(root,plan,old_plan,tile_plan,batches,curated,graph,cls_receipt,tile_receipt):
    raw=curated.read_bytes()
    if digest(raw)!=patch.CURATED:
        raise ValueError("Curated selection changed")
    rows=v2.rows(root,plan,old_plan)
    ordinals=json.loads(raw)["ordinals"]
    selected=[i for i in ordinals if rows[i]["split"] in ("development","calibration")]
    if len(selected)!=100:
        raise ValueError("Wrong development/calibration support")
    index,_=meta.archive_index(root)
    manifests={}
    def load(i):
        row=rows[i]
        if row["split"]=="held":raise ValueError("Held images forbidden")
        start=i//64*64
        folder=batches/f"batch-{start:03d}-{min(start+64,len(rows)):03d}"
        if start not in manifests:
            manifests[start]={x["ordinal"]:x for x in map(json.loads,(folder/"acquisition.jsonl").read_text().splitlines())}
        path=folder/f"{i:04d}.img"
        if path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe NOAA image")
        media=path.read_bytes()
        source=index[posixpath.basename(row["file"])]
        if (len(media)!=source.file_size or binascii.crc32(media)&0xffffffff!=source.CRC or
            acq.check_image(media,row["width"],row["height"])!=manifests[start][i]["sha256"]):
            raise ValueError("NOAA image provenance failed")
        return media
    enc=DinoOnnxEncoder.from_file(graph)
    parts=[[i for i in selected if rows[i]["split"]==k] for k in ("development","calibration")]
    if list(map(len,parts))!=[60,40]:raise ValueError("Wrong split cardinality")
    dev,cal=[np.stack([enc.descriptor(load(i)).astype(np.float64) for i in part]) for part in parts]
    w,b,fit=probe.logistic(dev,[rows[i]["label"] for i in parts[0]])
    cut,ba=probe.threshold(cal@w+b,[rows[i] for i in parts[1]])
    old=json.loads(cls_receipt.read_text())
    if (old["dino_threshold"]!=CLS_CUT or abs(cut-CLS_CUT)>TOL or
        abs(fit["final_objective"]-old["dino_fit"]["final_objective"])>TOL or
        ba!=old["dino_calibration_macro_balanced_accuracy"]):
        raise ValueError("Frozen CLS reproduction failed")
    heads=[]
    tile=tiled.run(root,plan,old_plan,tile_plan,batches,curated,graph,
                   capture_head=lambda w,b,cut:heads.append((w,b,cut)))
    prior=json.loads(tile_receipt.read_text())
    if (len(heads)!=1 or prior["threshold"]!=TILE_CUT or abs(heads[0][2]-TILE_CUT)>TOL or
        abs(tile["fit"]["final_objective"]-prior["fit"]["final_objective"])>TOL or
        tile["calibration_metrics"]!=prior["calibration_metrics"] or
        tile["localization_diagnostic"]!=prior["localization_diagnostic"] or
        tile["training_patches"]!=prior["training_patches"] or
        tile["development_pairs_retained_sorted"]!=prior["development_pairs_retained_sorted"]):
        raise ValueError("Frozen tile reproduction failed")
    tw,tb,tc=heads[0]
    private=canon({"schema":"finder-noaa-frozen-presence-heads-v1","graph_sha256":GRAPH_SHA256,
                   "curated_sha256":patch.CURATED,
                   "cls_reference_sha256":digest(cls_receipt.read_bytes()),
                   "tiled_reference_sha256":digest(tile_receipt.read_bytes()),
                   "cls":{"weights":w.tolist(),"bias":float(b),"threshold":CLS_CUT},
                   "tiles":{"weights":tw.tolist(),"bias":float(tb),"threshold":TILE_CUT}})
    return private,{"cls_calibration_ba":ba,"cls_threshold_difference":abs(cut-CLS_CUT),
                    "cls_fit_objective":fit["final_objective"],
                    "tile_threshold_difference":abs(tc-TILE_CUT),
                    "tile_calibration_ba":tile["calibration_macro_balanced_accuracy"],
                    "tile_fit_objective":tile["fit"]["final_objective"],
                    "tile_calibration_metrics_exact":True,"held_embedded":False,
                    "private_heads_sha256":digest(private)}


def evaluate(rows,scores,cut):
    y=np.array([r["label"] for r in rows]);prediction=np.asarray(scores)>=cut
    tows=defaultdict(list);paired=defaultdict(dict)
    for i,row in enumerate(rows):
        tows[tuple(row["group"][:2])].append(i)
        paired[tuple(row["group"])][row["label"]]=scores[i]
    per_tow=sorted((probe.metrics(y[ix],prediction[ix]) for ix in tows.values()),
                   key=lambda x:(x["tp"]+x["fn"],x["tp"],x["tn"]))
    pair_order=Counter()
    for vals in paired.values():
        if set(vals)!={0,1}:raise ValueError("Incomplete pair")
        d=vals[1]-vals[0]
        pair_order["fish_higher" if d>0 else "empty_higher" if d<0 else "tied"]+=1
    return {"all":probe.metrics(y,prediction),"anonymous_tows":per_tow,
            "macro_tow_balanced_accuracy":statistics.mean(x["balanced_accuracy"] for x in per_tow),
            "paired_order":dict(pair_order)}


def external(root,graph,head_bytes,head_sha):
    if digest(head_bytes)!=head_sha:raise ValueError("Head digest differs")
    heads=json.loads(head_bytes)
    if (heads["graph_sha256"]!=GRAPH_SHA256 or heads["curated_sha256"]!=patch.CURATED or
        heads["cls"]["threshold"]!=CLS_CUT or heads["tiles"]["threshold"]!=TILE_CUT):
        raise ValueError("Frozen heads mismatch")
    screen=(root/"screen.json").read_bytes()
    if digest(screen)!=SCREEN:raise ValueError("Wrong frozen screen")
    rows,pins=stress.inputs(root)
    media=(root/"media.json").read_bytes()
    manifest=json.loads(media)["rows"]
    scr=json.loads(screen)
    if scr["media_sha256"]!=digest(media):raise ValueError("Media receipt mismatch")
    ordinals=scr["retained_ordinals"]
    if len(ordinals)!=14 or sorted(set(ordinals))!=ordinals:
        raise ValueError("Unexpected stress support")
    selected=[rows[i] for i in ordinals]
    enc=DinoOnnxEncoder.from_file(graph)
    cw=np.array(heads["cls"]["weights"]);cb=heads["cls"]["bias"]
    tw=np.array(heads["tiles"]["weights"]);tb=heads["tiles"]["bias"]
    if cw.shape!=(384,) or tw.shape!=(384,) or not np.isfinite(cw).all() or not np.isfinite(tw).all():
        raise ValueError("Invalid head coefficients")
    cls_scores=[];tile_scores=[];loc=Counter();cls_time=[];tile_time=[]
    for i,row in zip(ordinals,selected):
        raw=(root/f"{i:03d}.png").read_bytes()
        if stress.check(raw,row,pins[i])!=manifest[i]["sha256"]:raise ValueError("Media changed")
        start=time.perf_counter()
        cls_scores.append(float(enc.descriptor(raw).astype(np.float64)@cw+cb))
        cls_time.append(time.perf_counter()-start)
        rgb=h._decode_rgb_bytes(raw)
        geometries=tiled.tile_geometry(*rgb.size,row["boxes"])
        ordered=[]
        start=time.perf_counter()
        for j,rect in enumerate(tiled.tiles(*rgb.size)):
            vec=tiled.encoded_tile(enc,rgb,rect)
            z=vec@tw+tb
            valid,pos=geometries[j]
            ordered.extend((float(z[k]),j,k) for k in valid)
        ordered.sort(key=lambda a:(-a[0],a[1],a[2]))
        tile_scores.append(float(np.mean([a[0] for a in ordered[:3]])))
        tile_time.append(time.perf_counter()-start)
        if row["label"]==1:
            loc["positive_images"]+=1
            loc["any_positive_patch_center"]+=any(bool(p) for _,p in geometries)
            _,j,k=ordered[0]
            loc["top_patch_center_inside_box"]+=k in geometries[j][1]
    return {"schema":"finder-afsc-external-stress-v1","plan_sha256":PLAN,
            "private_heads_sha256":head_sha,"screen_sha256":SCREEN,
            "images":len(selected),"pairs":len(selected)//2,
            "tow_proxies":len({tuple(r["group"][:2]) for r in selected}),
            "withheld_pairs":22-len(selected)//2,
            "cls":evaluate(selected,cls_scores,CLS_CUT),
            "tiles":evaluate(selected,tile_scores,TILE_CUT),
            "constant_empty":evaluate(selected,np.zeros(len(selected)),1.),
            "constant_fish":evaluate(selected,np.zeros(len(selected)),0.),
            "localization":dict(loc),"cls_median_seconds":statistics.median(cls_time),
            "tiles_median_seconds":statistics.median(tile_time),"afsc_fit_or_tune":False,
            "production_gate":False,"scientific_validation":False,
            "species_validation":False,"brazilian_independent_validation":False,
            "independence_certified":False,"descriptive_stress_only":True}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="command",required=True)
    a=sub.add_parser("reconstruct")
    for name in ("root","plan","old_plan","tile_plan","batches","curated","graph","cls_receipt","tile_receipt","head_output"):
        a.add_argument(name,type=Path)
    b=sub.add_parser("external")
    for name in ("root","graph","head_input"):
        b.add_argument(name,type=Path)
    b.add_argument("head_sha")
    args=parser.parse_args()
    if args.command=="reconstruct":
        raw,receipt=reconstruct(args.root,args.plan,args.old_plan,args.tile_plan,args.batches,args.curated,args.graph,args.cls_receipt,args.tile_receipt)
        private_write(args.head_output,raw)
    else:
        receipt=external(args.root,args.graph,args.head_input.read_bytes(),args.head_sha)
    print(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False))
