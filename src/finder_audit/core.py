"""Data contract, leakage checks and paired input interventions."""
import csv
import hashlib
import math
import random
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from .prediction import normalize_prediction,fixed_target_drop
from .paired_control import matched_control
from .event_support import event_diagnostics
from PIL import Image

@dataclass(frozen=True)
class Sample:
    path: Path
    label: str
    split: str
    group: str
    sequence: str
    box: tuple[int, int, int, int]

def load_manifest(path):
    path = Path(path).resolve()
    required = {"image","label","split","group","sequence","x0","y0","x1","y1"}
    rows = []
    seen = set()
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Manifest requires " + ", ".join(sorted(required)))
        for line, r in enumerate(reader, 2):
            try:
                im = (path.parent / r["image"]).resolve()
                if not im.is_relative_to(path.parent) or im in seen:
                    raise ValueError("Image path escapes dataset or is repeated")
                label, split, group, seq = (r[k].strip() for k in ("label","split","group","sequence"))
                if not all((label,group,seq)) or split not in ("train","validation","test"):
                    raise ValueError("Invalid metadata")
                x0,y0,x1,y1 = box = tuple(int(r[k]) for k in ("x0","y0","x1","y1"))
                with Image.open(im) as img:
                    w,h = img.size
                    if not (0<=x0<x1<=w and 0<=y0<y1<=h):
                        raise ValueError("Invalid bounding box")
                rows.append(Sample(im,label,split,group,seq,box))
                seen.add(im)
            except (ValueError,TypeError,AttributeError,OSError) as e:
                raise ValueError(f"Manifest line {line}: {e}") from e
    if not any(r.split=="test" for r in rows):
        raise ValueError("At least one test sample required")
    return rows

def image(s):
    with Image.open(s.path) as im:
        return im.convert("RGB")

def leakage(rows):
    maps = {k:defaultdict(set) for k in ("group","sequence","pixels")}
    for r in rows:
        im = image(r)
        digest = hashlib.sha256(str(im.size).encode()+im.tobytes()).hexdigest()
        for k,v in (("group",r.group),("sequence",(r.group,r.sequence)),("pixels",digest)):
            maps[k][v].add(r.split)
    return {k:[{"key":str(key),"splits":sorted(v)} for key,v in sorted(m.items())
               if len(v)>1] for k,m in maps.items()}

def variants(im, box, seed=42):
    pix = np.array(im.convert("RGB"))
    h,w = pix.shape[:2]
    x0,y0,x1,y1 = box
    bw,bh = x1-x0,y1-y0
    mask = np.zeros((h,w),dtype=bool)
    mask[y0:y1,x0:x1] = True
    def replace(selector):
        out=pix.copy()
        out[selector]=127
        return Image.fromarray(out)
    res={"original":im.copy(),"foreground_masked":replace(mask),"background_masked":replace(~mask)}
    rng=random.Random(seed)
    candidates=[(rng.randrange(w-bw+1),rng.randrange(h-bh+1)) for _ in range(64)]
    candidates += [(0,0),(w-bw,0),(0,h-bh),(w-bw,h-bh)]
    for x,y in candidates:
        if x+bw<=x0 or x>=x1 or y+bh<=y0 or y>=y1:
            control=np.zeros_like(mask)
            control[y:y+bh,x:x+bw]=True
            res["random_background_masked"]=replace(control)
            break
    return res

def metrics(pairs):
    n=len(pairs)
    acc=sum(a==b for a,b in pairs)/n
    f1=[]
    for label in sorted({a for a,_ in pairs}):
        tp=sum(a==b==label for a,b in pairs)
        fp=sum(a!=label and b==label for a,b in pairs)
        fn=sum(a==label and b!=label for a,b in pairs)
        f1.append(2*tp/(2*tp+fp+fn))
    z=1.96
    den=1+z*z/n
    center=(acc+z*z/(2*n))/den
    half=z*math.sqrt(acc*(1-acc)/n+z*z/(4*n*n))/den
    return {"n":n,"accuracy":acc,"macro_f1":sum(f1)/len(f1),
            "wilson_95_descriptive":[max(0,center-half),min(1,center+half)]}

def camera_accuracy(rows, variant, seed, replicates=2000, minimum_groups=5):
    """Equal-camera-weight descriptive mean and cluster bootstrap when supported."""
    groups=defaultdict(list)
    for row in rows:
        if variant in row["predictions"]:
            groups[row["group"]].append(row["label"]==row["predictions"][variant]["label"])
    if not groups:
        return None
    sites=np.array([np.mean(groups[k]) for k in sorted(groups)],dtype=float)
    result={"n_groups":len(sites),"equal_camera_accuracy":float(sites.mean()),
            "bootstrap_95":None}
    # Avoid a misleading narrow interval when there are too few camera clusters.
    if len(sites)>=minimum_groups:
        rng=np.random.default_rng(seed)
        means=sites[rng.integers(0,len(sites),(replicates,len(sites)))].mean(axis=1)
        result["bootstrap_95"]=[float(x) for x in np.quantile(means,[.025,.975])]
    return result

def audit(samples,predict,seed=42,*,near_duplicates=False,near_threshold=6,
          near_max_comparisons=2_000_000,near_max_matches=1000,near_method="dhash",
          near_rank_secondary=False):
    overlaps=leakage(samples)
    training={s.group for s in samples if s.split=="train"}
    rows=[]
    event_keys={}
    for i,s in enumerate(r for r in samples if r.split=="test"):
        preds={}
        for name,im in variants(image(s),s.box,seed+i).items():
            preds[name]=normalize_prediction(predict(im))
        row={"group":s.group,"label":s.label,"seen_group":s.group in training if training else None,"predictions":preds}
        rows.append(row)
        event_keys[id(row)]=s.sequence
    groups={"all_test":rows,"declared_seen_groups":[r for r in rows if r["seen_group"] is True],
            "declared_unseen_groups":[r for r in rows if r["seen_group"] is False]}
    groups.update({f"group:{g}":[r for r in rows if r["group"]==g] for g in sorted({r["group"] for r in rows})})
    groups.update({f"class:{label}":[r for r in rows if r["label"]==label] for label in sorted({r["label"] for r in rows})})
    results={}
    for group,selected in groups.items():
        if not selected:
            continue
        results[group]={}
        for name in sorted({k for r in selected for k in r["predictions"]}):
            paired=[r for r in selected if name in r["predictions"]]
            m=metrics([(r["label"],r["predictions"][name]["label"]) for r in paired])
            original=metrics([(r["label"],r["predictions"]["original"]["label"]) for r in paired])
            m["accuracy_drop_vs_paired_original"]=original["accuracy"]-m["accuracy"]
            m["prediction_change_rate"]=sum(r["predictions"][name]["label"]!=r["predictions"]["original"]["label"] for r in paired)/len(paired)
            m["camera_cluster_summary"]=camera_accuracy(paired,name,seed)
            m["fixed_true_class_score_drop"]=fixed_target_drop(paired,name)
            results[group][name]=m
    result = {"schema_version":1,"seed":seed,"split_leakage":overlaps,"train_metadata_available":bool(training),"n_test":len(rows),"metrics":results,"rows":rows,
              "matched_control": {name: matched_control(selected,seed) for name, selected in groups.items() if selected},
              "event_support": {name: event_diagnostics(((r,event_keys[id(r)]) for r in selected),seed)
                                for name, selected in groups.items() if selected}}
    if near_duplicates:
        from .near_duplicates import perceptual_candidates
        result["near_duplicates"] = perceptual_candidates(samples, threshold=near_threshold,
            max_comparisons=near_max_comparisons, max_matches=near_max_matches,
            method=near_method, rank_secondary=near_rank_secondary)
    return result
