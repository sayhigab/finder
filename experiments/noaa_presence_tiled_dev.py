"""Fixed 3x3 spatial tile diagnostic, V2 development/calibration only."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import binascii
import posixpath
import statistics
import time
import zipfile

import numpy as np
from PIL import Image
from finder_audit import naso_field_head as h
from finder_audit.source_photo_dino_onnx import DinoOnnxEncoder
import noaa_presence_metadata as meta
import noaa_presence_v2_acquire as v2
import noaa_presence_v2_select as selection
import noaa_presence_acquire as acq
import noaa_presence_probe as probe
import noaa_presence_patch_dev as patch

PLAN="efcbbfbc6516e1993f1783fe05143a9c422064e04551c0fe773264ac7013ebf5"

def tiles(w,height):
    tw,th=round(.4*w),round(.4*height)
    if min(tw,th)<=0:raise ValueError("Invalid tile dimensions")
    return [(round((w-tw)*c/2),round((height-th)*r/2),tw,th)
            for r in range(3) for c in range(3)]

def tile_geometry(w,height,boxes):
    result=[]
    for x,y,tw,th in tiles(w,height):
        shifted=[(bx-x,by-y,bw,bh) for bx,by,bw,bh in boxes]
        valid,positive=patch.patch_geometry(tw,th,shifted)
        result.append((valid,positive))
    return result

def pick(ordinal,indices):
    return sorted(indices,key=lambda z:hashlib.sha256(selection.prior.canon(
        ["finder-noaa-tile-v1",ordinal,z[0],z[1]])).hexdigest())[:8]

def valid_boxes(row,annotations,orientation,mode):
    w,height=row["width"],row["height"]
    b=annotations[row["id"]]
    if orientation!=1 or mode!="RGB" or not b or any(
        not (0<=x<w and 0<=y<height and bw>0 and bh>0 and x+bw<=w+1e-6 and y+bh<=height+1e-6)
        for x,y,bw,bh in b):
        return None
    return b

def encoded_tile(encoder,rgb,rect):
    x,y,w,height=rect
    tile=rgb.crop((x,y,x+w,y+height))
    stream=io.BytesIO();tile.save(stream,"PNG")
    vec=encoder.encode_image_bytes(stream.getvalue())[0,1:]
    if vec.shape!=(256,384) or not np.isfinite(vec).all():raise ValueError("Invalid spatial tokens")
    norms=np.linalg.norm(vec,axis=1)
    if not np.isfinite(norms).all() or np.any(norms<=0):raise ValueError("Invalid token norms")
    return vec.astype(np.float64)/norms[:,None]

def chosen_patch_vectors(encoder,rgb,selected):
    geometry=tiles(*rgb.size)
    cache={j:encoded_tile(encoder,rgb,geometry[j]) for j in sorted({j for j,_ in selected})}
    return np.stack([cache[j][k] for j,k in selected]),len(cache)

def run(root,plan,old_plan,tile_plan,batches,curated,graph,capture_head=None):
    if hashlib.sha256(tile_plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Wrong tiled plan")
    raw=curated.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=patch.CURATED:raise ValueError("Wrong curated selection")
    obj=json.loads(raw);rows=v2.rows(root,plan,old_plan)
    chosen=[i for i in obj["ordinals"] if rows[i]["split"] in ("development","calibration")]
    if len(chosen)!=100:raise ValueError("Unexpected train/calibration count")
    index,_=meta.archive_index(root)
    ids={rows[i]["id"] for i in chosen};boxes=defaultdict(list)
    with zipfile.ZipFile(io.BytesIO(meta.read(root,meta.A))) as z:
        data=json.loads(meta.check(z.read(z.infolist()[0]),*meta.INNER))
    for a in data["annotations"]:
        if a["image_id"] in ids and a["category_id"]==1:boxes[a["image_id"]].append(a["bbox"])
    manifests={}
    for i in chosen:
        start=i//64*64;stop=min(start+64,len(rows));folder=batches/f"batch-{start:03d}-{stop:03d}"
        if start not in manifests:
            manifests[start]={x["ordinal"]:x for x in map(json.loads,(folder/"acquisition.jsonl").read_text().splitlines())}
    def image_data(i):
        row=rows[i]
        if row["split"]=="held":raise ValueError("Held image forbidden")
        start=i//64*64;stop=min(start+64,len(rows));folder=batches/f"batch-{start:03d}-{stop:03d}"
        path=folder/f"{i:04d}.img";entry=manifests[start][i];source=index[posixpath.basename(row["file"])]
        if path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe image path")
        media=path.read_bytes()
        if (len(media)!=source.file_size or binascii.crc32(media)&0xffffffff!=source.CRC
            or acq.check_image(media,row["width"],row["height"])!=entry["sha256"]):
            raise ValueError("Image provenance mismatch")
        with Image.open(io.BytesIO(media)) as im:orientation=im.getexif().get(274,1);mode=im.mode
        return row,h._decode_rgb_bytes(media),orientation,mode
    train_pairs=defaultdict(dict)
    for i in chosen:
        if rows[i]["split"]=="development":train_pairs[tuple(rows[i]["group"])][rows[i]["label"]]=i
    # Establish support solely from source metadata/pixels and fixed geometry, before encoder.
    prepared=[];support=Counter();dropped=0
    for key,group in train_pairs.items():
        if set(group)!={0,1}:raise ValueError("Unpaired development group")
        rp,positive,op,mp=image_data(group[1]);rn,negative,on,mn=image_data(group[0])
        b=valid_boxes(rp,boxes,op,mp)
        if b is None or on!=1 or mn!="RGB":
            dropped+=1;continue
        pgeo=tile_geometry(*positive.size,b);ngeo=tile_geometry(*negative.size,[])
        candidates=[(j,k) for j,(_,pos) in enumerate(pgeo) for k in pos]
        if not candidates:
            dropped+=1;continue
        psel=pick(group[1],candidates)
        nsel=pick(group[0],[(j,k) for j,(valid,_) in enumerate(ngeo) for k in valid])
        if not psel or not nsel:raise ValueError("Empty fixed patch selection")
        prepared.append((positive,negative,psel,nsel));support[key[0]]+=1
    if len(support)!=3 or any(v<8 for v in support.values()):
        return {"status":"insufficient_tiled_support","development_pairs_retained_sorted":sorted(support.values()),
                "development_pairs_dropped":dropped,"held_images_opened":False,"training_performed":False}
    encoder=DinoOnnxEncoder.from_file(graph)
    patches=[];labels=[];sizes=[];dev_tile_calls=0;development_started=time.perf_counter()
    for positive,negative,psel,nsel in prepared:
        for label,rgb,indices in ((1,positive,psel),(0,negative,nsel)):
            vv,n=chosen_patch_vectors(encoder,rgb,indices);dev_tile_calls+=n
            patches.extend(vv);labels.extend([label]*len(vv));sizes.append(len(vv))
    n=sum(support.values())
    weights=[1/(2*n*size) for size in sizes for _ in range(size)]
    w,b,fit=patch.fitting(patches,labels,weights)
    dev_seconds=time.perf_counter()-development_started
    cal_rows=[];scores=[];loc_count=Counter();cal_times=[]
    for i in chosen:
        if rows[i]["split"]!="calibration":continue
        row,rgb,orientation,mode=image_data(i)
        bb=valid_boxes(row,boxes,orientation,mode)
        geometries=tile_geometry(*rgb.size,bb or [])
        t=time.perf_counter()
        ordered=[]
        for j,rect in enumerate(tiles(*rgb.size)):
            vec=encoded_tile(encoder,rgb,rect);z=vec@w+b
            valid,pos=geometries[j]
            ordered.extend((float(z[k]),j,k) for k in valid)
        ordered.sort(key=lambda item:(-item[0],item[1],item[2]))
        scores.append(float(np.mean([item[0] for item in ordered[:3]])))
        cal_times.append(time.perf_counter()-t);cal_rows.append(row)
        if row["label"]==1 and bb is not None:
            loc_count["valid_box_positive_images"]+=1
            loc_count["any_positive_patch_center"]+=any(bool(p) for _,p in geometries)
            _,j,k=ordered[0]
            loc_count["top_patch_center_inside_box"]+=k in geometries[j][1]
    scores=np.asarray(scores);cut,ba=probe.threshold(scores,cal_rows)
    if capture_head is not None:
        capture_head(w.copy(),float(b),float(cut))
    return {"schema":"finder-noaa-tiled-dev-v1","plan_sha256":PLAN,"status":"calibration_only",
            "development_pairs_retained_sorted":sorted(support.values()),"development_pairs_dropped":dropped,
            "training_patches":len(patches),"development_encoder_tile_calls":dev_tile_calls,
            "development_fit_seconds":dev_seconds,"fit":fit,"calibration_images":len(cal_rows),
            "calibration_encoder_tile_calls":9*len(cal_rows),"calibration_median_seconds_per_image":statistics.median(cal_times),
            "calibration_total_seconds":sum(cal_times),"calibration_macro_balanced_accuracy":ba,
            "threshold":float(cut) if np.isfinite(cut) else str(cut),"calibration_metrics":probe.evaluate(cal_rows,scores,cut),
            "localization_diagnostic":dict(loc_count),"reference_cls_calibration_macro_balanced_accuracy":.575,
            "training_performed":True,"held_images_opened":False,"scientific_validation":False,
            "species_validation":False,"production_gate":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","old_plan","tile_plan","batches","curated","graph"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.old_plan,a.tile_plan,a.batches,a.curated,a.graph),
                     sort_keys=True,indent=2,allow_nan=False))
