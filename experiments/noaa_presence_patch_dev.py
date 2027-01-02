"""Fixed patch-token diagnostic on V2 development and calibration only."""
import argparse
from collections import Counter,defaultdict
import hashlib
import io
import json
from pathlib import Path
import binascii
import posixpath

import numpy as np
from PIL import Image
from finder_audit import naso_field_head as h
from finder_audit.source_photo_dino_onnx import DinoOnnxEncoder
import noaa_presence_metadata as meta
import noaa_presence_v2_acquire as v2
import noaa_presence_v2_select as selection
import noaa_presence_acquire as acq
import noaa_presence_probe as probe

PLAN="c4a5985a670125578dc33e84307ed0c769c66a0331cb049097da321ae55e10a8"
CURATED="aea08aa8d22511cea708eb61f236266e36da6a4f31186ac62dc6ff3126d83d57"
def patch_geometry(w,hgt,boxes):
    left,top,nw,nh=h._letterbox_rect((w,hgt))
    valid=[];positive=[]
    for r in range(16):
        for c in range(16):
            x0,y0=14*c,14*r;x1,y1=x0+14,y0+14
            if not (left<=x0<x1<=left+nw and top<=y0<y1<=top+nh):continue
            i=r*16+c;valid.append(i)
            x=(x0+7-left)*w/nw;y=(y0+7-top)*hgt/nh
            if any(bx<=x<=bx+bw and by<=y<=by+bh for bx,by,bw,bh in boxes):positive.append(i)
    if len(valid)<3:raise ValueError("Insufficient valid patch centers")
    return valid,positive

def fitting(x,y,weights):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64);weights=np.asarray(weights,dtype=np.float64)
    if x.ndim!=2 or y.shape!=(len(x),) or weights.shape!=y.shape or not np.isfinite(x).all() or not np.isclose(weights.sum(),1) or set(y)!={0.,1.}:
        raise ValueError("Invalid patch development data")
    w=np.zeros(x.shape[1]);b=0.
    def objective():
        z=x@w+b
        return float(np.sum(weights*(np.logaddexp(0.,z)-y*z))+.005*(w@w))
    initial=objective()
    for _ in range(1500):
        p=np.exp(-np.logaddexp(0.,-(x@w+b)))
        err=weights*(p-y)
        w-=.5*(x.T@err+.01*w);b-=.5*float(err.sum())
    final=objective()
    if not np.isfinite(final) or final>initial+1e-12:raise ValueError("Invalid optimizer")
    return w,b,{"initial_objective":initial,"final_objective":final}

def run(root,plan,old_plan,patch_plan,batches,curated,graph):
    if hashlib.sha256(patch_plan.read_bytes()).hexdigest()!=PLAN:raise ValueError("Wrong patch plan")
    raw=curated.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CURATED:raise ValueError("Wrong curated selection")
    obj=json.loads(raw);rows=v2.rows(root,plan,old_plan)
    chosen=[i for i in obj["ordinals"] if rows[i]["split"] in ("development","calibration")]
    if len(chosen)!=100:raise ValueError("Unexpected development/calibration support")
    # Manifest metadata is read for chosen rows only; held media not opened.
    index,_=meta.archive_index(root)
    import zipfile
    with zipfile.ZipFile(io.BytesIO(meta.read(root,meta.A))) as z:
        data=json.loads(meta.check(z.read(z.infolist()[0]),*meta.INNER))
    ids={rows[i]["id"] for i in chosen};boxes=defaultdict(list)
    for a in data["annotations"]:
        if a["image_id"] in ids and a["category_id"]==1:boxes[a["image_id"]].append(a["bbox"])
    manifests={}
    for i in chosen:
        start=i//64*64;stop=min(start+64,len(rows));folder=batches/f"batch-{start:03d}-{stop:03d}"
        if start not in manifests:manifests[start]={x["ordinal"]:x for x in map(json.loads,(folder/"acquisition.jsonl").read_text().splitlines())}
    enc=DinoOnnxEncoder.from_file(graph)
    def image_data(i):
        row=rows[i]
        if row["split"]=="held":raise ValueError("Held image forbidden")
        start=i//64*64;stop=min(start+64,len(rows));folder=batches/f"batch-{start:03d}-{stop:03d}"
        path=folder/f"{i:04d}.img";entry=manifests[start][i]
        source=index[posixpath.basename(row["file"])]
        media=path.read_bytes()
        if (path.is_symlink() or not path.is_file() or path.stat().st_mode&0o077 or
            len(media)!=source.file_size or binascii.crc32(media)&0xffffffff!=source.CRC or
            acq.check_image(media,row["width"],row["height"])!=entry["sha256"]):
            raise ValueError("Image provenance mismatch")
        with Image.open(io.BytesIO(media)) as im:orientation=im.getexif().get(274,1);mode=im.mode
        return row,media,orientation,mode
    def box_info(row,orientation,mode):
        w,hgt=row["width"],row["height"];b=boxes[row["id"]]
        if orientation!=1 or mode!="RGB" or not b or any(not (0<=x<w and 0<=y<hgt and bw>0 and bh>0 and x+bw<=w+1e-6 and y+bh<=hgt+1e-6) for x,y,bw,bh in b):
            return None
        return patch_geometry(w,hgt,b)
    def tokens(media,w,hgt):
        vec=enc.encode_image_bytes(media)[0,1:]
        if vec.shape!=(256,384) or not np.isfinite(vec).all():raise ValueError("Invalid spatial tokens")
        norms=np.linalg.norm(vec,axis=1)
        if not np.isfinite(norms).all() or np.any(norms<=0):raise ValueError("Invalid token norms")
        return vec.astype(np.float64)/norms[:,None]
    def pick(i,indices):
        return sorted(indices,key=lambda j:hashlib.sha256(selection.prior.canon(["finder-noaa-patch-v1",i,j])).hexdigest())[:8]
    pairs=defaultdict(dict)
    for i in chosen:
        if rows[i]["split"]=="development":pairs[tuple(rows[i]["group"])][rows[i]["label"]]=i
    patches=[];labels=[];image_sets=[];support=Counter()
    dropped=0
    for key,group in pairs.items():
        if set(group)!={0,1}:raise ValueError("Unpaired development")
        ri,mi,oi,modei=image_data(group[1]); re,me,oe,modee=image_data(group[0])
        geometry=box_info(ri,oi,modei)
        if geometry is None or not geometry[1] or oe!=1 or modee!="RGB":
            dropped+=1;continue
        valid_empty,_=patch_geometry(re["width"],re["height"],[])
        pos=pick(group[1],geometry[1]);neg=pick(group[0],valid_empty)
        for label,media,ro,indices in ((1,mi,ri,pos),(0,me,re,neg)):
            vv=tokens(media,ro["width"],ro["height"])[indices]
            patches.extend(vv);labels.extend([label]*len(vv));image_sets.append(len(vv))
        support[key[0]]+=1
    if len(support)!=3 or any(v<8 for v in support.values()):
        return {"status":"insufficient_patch_support","development_pairs_retained_sorted":sorted(support.values()),
                "development_pairs_dropped":dropped,"training_performed":False,"held_images_opened":False}
    n=sum(support.values())
    weights=[1/(2*n*size) for size in image_sets for _ in range(size)]
    w,b,fit=fitting(patches,labels,weights)
    cal_rows=[];scores=[];loc_count=Counter()
    for i in chosen:
        if rows[i]["split"]!="calibration":continue
        row,media,orientation,mode=image_data(i)
        iw,ih=row["width"],row["height"]
        if orientation in (5,6,7,8):iw,ih=ih,iw
        valid,_=patch_geometry(iw,ih,[])
        x=tokens(media,iw,ih);logits=x@w+b
        order=sorted(valid,key=lambda j:(-logits[j],j))
        scores.append(float(np.mean(logits[order[:3]])));cal_rows.append(row)
        if row["label"]==1:
            inf=box_info(row,orientation,mode)
            if inf is not None:
                loc_count["valid_box_positive_images"]+=1
                loc_count["any_positive_patch_center"]+=bool(inf[1])
                loc_count["top_patch_center_inside_box"]+=order[0] in inf[1]
    scores=np.asarray(scores);cut,ba=probe.threshold(scores,cal_rows)
    return {"schema":"finder-noaa-patch-dev-v1","plan_sha256":PLAN,"status":"calibration_only",
            "development_pairs_retained_sorted":sorted(support.values()),"development_pairs_dropped":dropped,
            "training_patches":len(patches),"fit":fit,"calibration_images":len(cal_rows),
            "calibration_macro_balanced_accuracy":ba,"threshold":float(cut) if np.isfinite(cut) else str(cut),
            "calibration_metrics":probe.evaluate(cal_rows,scores,cut),"localization_diagnostic":dict(loc_count),
            "reference_cls_calibration_macro_balanced_accuracy":.575,
            "training_performed":True,"held_images_opened":False,"scientific_validation":False,
            "species_validation":False,"production_gate":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("root","plan","old_plan","patch_plan","batches","curated","graph"):p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.old_plan,a.patch_plan,a.batches,a.curated,a.graph),sort_keys=True,indent=2,allow_nan=False))
