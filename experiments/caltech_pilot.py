"""Small reproducible pilot on Caltech Camera Traps (CDLA-Permissive-1.0).

Beery, Van Horn & Perona, Recognition in Terra Incognita (ECCV 2018).
Source: https://lila.science/datasets/caltech-camera-traps
License: https://cdla.dev/permissive-1-0/
The local resized copies are derived from the original images. Do not redistribute
them without preserving source credits, license and modification notices.
"""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
import numpy as np
from PIL import Image
from sklearn.linear_model import LogisticRegression
from finder_audit.core import load_manifest, image, audit
from finder_audit.report import write_report

BASE="https://storage.googleapis.com/public-datasets-lila/"
BOXES=BASE+"caltechcameratraps/labels/caltech_bboxes_20200316.json"
SPLITS=BASE+"caltechcameratraps/CaltechCameraTrapsSplits_v0.json"
IMAGES=BASE+"caltech-unzipped/cct_images/"
TRAIN=("33","43","108")
HOLDOUT=("40","46","78")
LABELS={1:"opossum",3:"raccoon"}
SEED=42

def download(url, limit):
    with urlopen(url,timeout=25) as response:
        content=response.read(limit+1)
    if len(content)>limit: raise ValueError("Download exceeded cap")
    return content

def prepare(folder, boxes, splits):
    data=json.loads(boxes.read_bytes())
    split=json.loads(splits.read_bytes())["splits"]
    assert set(TRAIN)<=set(split["eccv_train"]) and set(HOLDOUT)<=set(split["eccv_val"])
    images={i["id"]:i for i in data["images"]}
    anns=defaultdict(list)
    for a in data["annotations"]: anns[a["image_id"]].append(a)
    pools=defaultdict(dict)
    for k,aa in sorted(anns.items()):
        if len(aa)!=1 or aa[0]["category_id"] not in LABELS: continue
        i=images[k]
        g=i["location"]
        if g not in TRAIN+HOLDOUT or not i.get("seq_id"): continue
        x,y,w,h=aa[0]["bbox"]
        if w<30 or h<30 or x<0 or y<0 or x+w>i["width"]+1 or y+h>i["height"]+1: continue
        pools[g,aa[0]["category_id"]].setdefault(i["seq_id"],(i,aa[0]))
    rng=random.Random(SEED)
    selected=[]
    used=set()
    for g in TRAIN+HOLDOUT:
        for label in LABELS:
            candidates=list(pools[g,label].values())
            rng.shuffle(candidates)
            available=[(i,a) for i,a in candidates if i["seq_id"] not in used]
            n=12 if g in TRAIN else 8
            if len(available)<n: raise ValueError("Insufficient sequence-disjoint candidates")
            for j,(i,a) in enumerate(available[:n]):
                used.add(i["seq_id"])
                selected.append((i,a,"train" if g in TRAIN and j<8 else "test"))
    folder.mkdir(parents=True,exist_ok=False)
    (folder/"images").mkdir()
    def fetch(record):
        i,a,split=record
        raw=download(IMAGES+i["file_name"],10_000_000)
        with Image.open(BytesIO(raw)) as original:
            im=original.convert("RGB")
            if im.size!=(i["width"],i["height"]): raise ValueError("Unexpected original dimensions")
            ow,oh=im.size
            im.thumbnail((320,320),Image.Resampling.LANCZOS)
            nw,nh=im.size
            x,y,w,h=a["bbox"]
            box=[max(0,math.floor(x*nw/ow)),max(0,math.floor(y*nh/oh)),min(nw,math.ceil((x+w)*nw/ow)),min(nh,math.ceil((y+h)*nh/oh))]
            name="images/"+i["id"]+".png"
            im.save(folder/name)
        alias=("known-"+str(TRAIN.index(i["location"])+1) if i["location"] in TRAIN else "holdout-"+str(HOLDOUT.index(i["location"])+1))
        return [name,LABELS[a["category_id"]],split,alias,i["seq_id"],*box],{"id":i["id"],"rights_holder":i.get("rights_holder"),"source":IMAGES+i["file_name"],"modification":"Resized, RGB PNG"}
    with ThreadPoolExecutor(max_workers=8) as pool:
        output=list(pool.map(fetch,selected))
    with (folder/"manifest.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f)
        w.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
        w.writerows(r for r,_ in output)
    (folder/"credits.json").write_text(json.dumps([c for _,c in output],indent=2))
    return folder/"manifest.csv"

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--metadata",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    args.metadata.mkdir(parents=True,exist_ok=True)
    for name,url in (("boxes.json",BOXES),("splits.json",SPLITS)):
        dest=args.metadata/name
        if not dest.exists(): dest.write_bytes(download(url,40_000_000))
    manifest=prepare(args.output/"dataset",args.metadata/"boxes.json",args.metadata/"splits.json")
    samples=load_manifest(manifest)
    train=[s for s in samples if s.split=="train"]
    def feature(im):
        return np.asarray(im.resize((48,48),Image.Resampling.BILINEAR),dtype="float32").ravel()/255
    model=LogisticRegression(random_state=SEED,max_iter=1000)
    model.fit(np.stack([feature(image(s)) for s in train]),[s.label for s in train])
    def predict(im):
        probs=model.predict_proba(feature(im)[None,:])[0]
        j=int(probs.argmax())
        return str(model.classes_[j]),float(probs[j])
    result=audit(samples,predict,SEED)
    write_report({"caltech_raw_pixel_baseline":result},args.output)
    print("Train",len(train),"test",result["n_test"])
    print("Leakage counts",{k:len(v) for k,v in result["split_leakage"].items()})
    for group in ("declared_seen_groups","declared_unseen_groups"):
        print(group,{name:(v["n"],round(v["accuracy"],3)) for name,v in result["metrics"][group].items()})

if __name__=="__main__": main()
