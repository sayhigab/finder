"""Fixed development-only generic fish-presence probe, not taxon inference."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path

import numpy as np
from finder_audit.source_photo_dino_onnx import DinoOnnxEncoder
import noaa_presence_acquire as acq
import noaa_presence_duplicates as dup
import noaa_presence_select as select

def logistic(x,y):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.ndim!=2 or y.shape!=(len(x),) or set(y)!={0.,1.} or not np.isfinite(x).all():
        raise ValueError("Invalid development subset")
    w=np.zeros(x.shape[1],dtype=np.float64);b=0.
    def objective():
        z=x@w+b
        return float(np.mean(np.logaddexp(0.,z)-y*z)+.005*(w@w))
    initial=objective()
    for _ in range(1500):
        z=x@w+b
        p=np.exp(-np.logaddexp(0.,-z))
        error=p-y
        w-=.5*(x.T@error/len(x)+.01*w)
        b-=.5*float(error.mean())
    final=objective()
    if not np.isfinite(final) or final>initial+1e-12:raise ValueError("Invalid fixed optimizer")
    return w,b,{"initial_objective":initial,"final_objective":final}

def metrics(y,p):
    actual=np.asarray(y);pred=np.asarray(p,dtype=bool)
    tp=int(np.count_nonzero((actual==1)&pred));tn=int(np.count_nonzero((actual==0)&~pred))
    fp=int(np.count_nonzero((actual==0)&pred));fn=int(np.count_nonzero((actual==1)&~pred))
    if not tp+fn or not tn+fp:raise ValueError("Both classes required")
    recall=tp/(tp+fn);specificity=tn/(tn+fp)
    return {"tp":tp,"tn":tn,"fp":fp,"fn":fn,"fish_recall":recall,
            "empty_specificity":specificity,"balanced_accuracy":(recall+specificity)/2}

def by_location(rows):
    groups=defaultdict(list)
    for i,row in enumerate(rows):groups[row["group"][0]].append(i)
    return groups

def threshold(score,rows):
    y=np.array([r["label"] for r in rows]);groups=by_location(rows)
    if not np.isfinite(score).all() or len(groups)!=2:raise ValueError("Invalid calibration data")
    unique=np.unique(score)
    choices=[float("-inf"),float("inf"),0.,*((unique[:-1]+unique[1:])/2)]
    def evaluate(t):
        p=score>=t
        return float(np.mean([metrics(y[ix],p[ix])["balanced_accuracy"] for ix in groups.values()]))
    winner=min(choices,key=lambda t:(-evaluate(t),abs(t),t))
    return winner,evaluate(winner)

def paired_order(rows,score):
    groups=defaultdict(dict)
    for i,row in enumerate(rows):groups[tuple(row["group"])][row["label"]]=score[i]
    result=Counter()
    for pair in groups.values():
        if set(pair)!={0,1}:raise ValueError("Unpaired retained group")
        gap=pair[1]-pair[0]
        result["fish_higher" if gap>0 else "empty_higher" if gap<0 else "tied"]+=1
    return dict(result)

def evaluate(rows,score,cut):
    y=np.array([r["label"] for r in rows]);p=score>=cut
    by=by_location(rows);order=sorted(by,key=lambda k:select.order("location",k))
    return {"all":metrics(y,p),"locations":[metrics(y[by[k]],p[by[k]]) for k in order],
            "paired_order":paired_order(rows,score)}

def one_hot(dev,others):
    vocab=sorted({(i,select.canon(row["group"][i])) for row in dev for i in (2,3,4)})
    col={item:i for i,item in enumerate(vocab)};outputs=[]
    for rows in [dev,*others]:
        x=np.zeros((len(rows),len(vocab)))
        for i,row in enumerate(rows):
            for field in (2,3,4):
                j=col.get((field,select.canon(row["group"][field])))
                if j is not None:x[i,j]=1.
        outputs.append(x)
    return outputs

def run(root,plan,model_plan,batches,exclusion_file,graph):
    if hashlib.sha256(model_plan.read_bytes()).hexdigest()!=dup.MODEL_PLAN:
        raise ValueError("Wrong model plan")
    checks=dup.run(root,plan,model_plan,batches,exclusion_file)
    raw=exclusion_file.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=checks["private_exclusions_sha256"]:
        raise ValueError("Wrong exclusions")
    excluded=set(json.loads(raw)["excluded_ordinals"])
    rows,paths,stored=dup.verified_inputs(root,plan,batches)
    splits=defaultdict(list)
    for i,row in enumerate(rows):
        if i not in excluded:splits[(row["split"],row["kind"])].append((i,row))
    for split,n in (("development",4),("calibration",2),("held",2)):
        paired=[row for _,row in splits[(split,"paired")]]
        counts=Counter(row["group"][0] for row in paired)
        if len(counts)!=n or any(v<16 for v in counts.values()):
            return {"status":"insufficient_group_support","duplicate_screen":checks,
                    "training_performed":False,"species_validation":False}
        pairs=defaultdict(list)
        for row in paired:pairs[tuple(row["group"])].append(row["label"])
        if any(sorted(v)!=[0,1] for v in pairs.values()):raise ValueError("Unpaired group")
    parts=[[row for _,row in splits[(s,"paired")]] for s in ("development","calibration","held")]
    enc=DinoOnnxEncoder.from_file(graph)
    def vecs(items):
        vec=[]
        for i,_ in items:
            raw=paths[i].read_bytes()
            if hashlib.sha256(raw).hexdigest()!=stored[i]["sha256"]:raise ValueError("Image changed")
            value=enc.descriptor(raw)
            if value.shape!=(384,) or not np.isfinite(value).all():raise ValueError("Invalid feature")
            vec.append(value.astype(np.float64))
        return np.stack(vec) if vec else np.empty((0,384))
    # Fit and threshold before extracting any held embeddings.
    dev=vecs(splits[("development","paired")]);cal=vecs(splits[("calibration","paired")])
    dy=[r["label"] for r in parts[0]]
    w,b,fit=logistic(dev,dy)
    cut,cal_bal=threshold(cal@w+b,parts[1])
    md,mc,mh=one_hot(parts[0],parts[1:])
    mw,mb,mfit=logistic(md,dy)
    mcut,mcal=threshold(mc@mw+mb,parts[1])
    held=vecs(splits[("held","paired")])
    out_metrics={"dino_logistic":evaluate(parts[2],held@w+b,cut),
                 "metadata_logistic":evaluate(parts[2],mh@mw+mb,mcut),
                 "constant_empty":evaluate(parts[2],np.zeros(len(held)),1.),
                 "constant_fish":evaluate(parts[2],np.zeros(len(held)),0.)}
    crabs={}
    for split in ("development","calibration","held"):
        cv=vecs(splits[(split,"crab_control")])
        crabs[split]={"total":len(cv),"fish_positive":int(np.count_nonzero(cv@w+b>=cut))}
    def cut_repr(t):return float(t) if np.isfinite(t) else ("always_empty" if t>0 else "always_fish")
    return {"schema":"finder-noaa-generic-presence-dev-v1","status":"exploratory_only",
            "model_plan_sha256":dup.MODEL_PLAN,"selection_sha256":acq.EXPECTED_SELECTION,
            "duplicate_screen":checks,"dino_fit":fit,"metadata_fit":mfit,
            "dino_calibration_macro_balanced_accuracy":cal_bal,"metadata_calibration_macro_balanced_accuracy":mcal,
            "dino_threshold":cut_repr(cut),"metadata_threshold":cut_repr(mcut),"held_results":out_metrics,
            "crab_control_not_assumed_empty":crabs,"training_performed":True,
            "training_scope":"generic_presence_probe_not_species","scientific_validation":False,
            "species_validation":False,"brazilian_independent_validation":False,"production_gate":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","model_plan","batches","exclusion_file","graph"):p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.model_plan,a.batches,a.exclusion_file,a.graph),sort_keys=True,indent=2,allow_nan=False))
