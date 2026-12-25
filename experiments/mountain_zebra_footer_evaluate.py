"""Test-only matched border interventions on the locked Mountain Zebra pilot."""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import platform

import numpy as np
from PIL import Image, __version__ as pillow_version
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from evaluate_locked import raw_feature
from evaluate_swg import frozen_feature
from finder_audit.paired_event_accuracy import paired_event_accuracy
from mountain_zebra_pilot_evaluate import HERE, masks, pinned_review, export_paired_input
from mountain_zebra_pilot_media import SELECTION, locked, path


def border_mask(im, side):
    """Exact same number of pixel positions for both interventions."""
    if im.mode != "RGB" or side not in ("top", "bottom") or im.height < 2:
        raise ValueError("Expected RGB image with disjoint top/bottom borders")
    h = max(1, im.height // 20)
    start = 0 if side == "top" else im.height - h
    pixels = np.asarray(im)
    changed = int(np.any(pixels[start:start+h] != 0, axis=2).sum())
    out = im.copy()
    out.paste((0,0,0), (0,start,im.width,start+h))
    return out, {"masked_pixels": im.width*h, "changed_pixels": changed,
                 "image_pixels": im.width*im.height}


def compare(events, test, targets, first, second):
    y = targets[test]
    ids = np.flatnonzero(test)
    if first.shape != y.shape or second.shape != y.shape:
        raise ValueError("Predictions must cover the identical test cohort")
    rows = [(events[i]["event"],str(events[i]["stratum"]),str(actual),str(a),str(b))
            for i,actual,a,b in zip(ids,y,first,second)]
    result = paired_event_accuracy(rows)
    strata = np.array([events[i]["stratum"] for i in ids])
    a,b = first==y,second==y
    expected = {"both_correct":int((a&b).sum()),"first_only_correct":int((a&~b).sum()),
                "second_only_correct":int((~a&b).sum()),"both_incorrect":int((~a&~b).sum())}
    for key,value in expected.items():
        if result[key]!=value:
            raise AssertionError("Paired correctness mismatch")
    for key,pred in (("first",first),("second",second)):
        np.testing.assert_allclose(result[key+"_accuracy"],accuracy_score(y,pred),rtol=0,atol=1e-12)
        macro = np.mean([accuracy_score(y[strata==s],pred[strata==s]) for s in sorted(set(strata))])
        np.testing.assert_allclose(result[key+"_macro_stratum_accuracy"],macro,rtol=0,atol=1e-12)
    return result


def matrix_digest(matrix):
    return hashlib.sha256(matrix.astype("<f8",copy=False).tobytes()).hexdigest()


def extract_matrix(directory,events,hashes,extract,indices,side=None):
    # The selected cohort has exactly one image per event, verified below.
    values=[];counts=Counter()
    for ordinal,i in enumerate(indices):
        raw=path(directory,int(i),0).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=hashes[i]:
            raise ValueError("Frame changed during inference")
        with Image.open(BytesIO(raw)) as im:
            rgb=im.convert("RGB")
            if side is not None:
                rgb,stats=border_mask(rgb,side)
                counts.update(stats)
                counts["images"]+=1
                counts["unchanged_images"]+=int(stats["changed_pixels"]==0)
            values.append(np.stack([extract(rgb)]).astype(np.float64).mean(axis=0))
        if (ordinal+1)%30==0:
            print(side or "original",ordinal+1,flush=True)
    matrix=np.stack(values)
    if not np.isfinite(matrix).all():
        raise ValueError("Nonfinite features")
    return matrix,dict(counts)


def fit_original(matrix,events,prior):
    far,near,test=masks(events)
    targets=np.array([int(e["label_ordinal"]) for e in events])
    if matrix.shape!=(263,prior["feature_dimension"]) or matrix_digest(matrix)!=prior["feature_digest_sha256"]:
        raise ValueError("Original feature digest differs from prior pilot")
    models=[];predictions=[]
    for arm,mask in (("far",far),("near",near)):
        estimator=LogisticRegression(C=1,max_iter=2000,random_state=42)
        model=make_pipeline(StandardScaler(),estimator)
        with threadpool_limits(limits=2):
            model.fit(matrix[mask],targets[mask])
            pred=model.predict(matrix[test])
            fit={"train_events":int(mask.sum()),"train_correct":int((model.predict(matrix[mask])==targets[mask]).sum()),
                 "iterations":int(estimator.n_iter_.max())}
        if tuple(model.classes_)!=(1,2) or estimator.n_iter_.max()>=2000 or fit!=prior[arm+"_fit"]:
            raise ValueError("Original fit differs from prior pilot")
        models.append(model);predictions.append(pred)
    if compare(events,test,targets,*predictions)!=prior["paired_test"]:
        raise ValueError("Original paired report differs from prior pilot")
    return models,predictions,test,targets


def evaluate(directory, export_paired_inputs=False):
    events=locked(directory)
    preflight,review=pinned_review(directory)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    if len(hashes)!=len(events) or any(len(e["frames"])!=1 for e in events):
        raise ValueError("Expected one verified image per event")
    prior_path=HERE/"MOUNTAIN_ZEBRA_PILOT_METRICS.json"
    prior=json.loads(prior_path.read_text())
    feature,metadata=frozen_feature("resnet50_frozen",directory/"weights")
    if metadata!=prior["model"]:
        raise ValueError("Frozen model differs from prior pilot")
    representations=(("raw_rgb_48",raw_feature),("resnet50_frozen",feature))
    # Verify both originals before exploring any intervention outcomes.
    originals={}
    for name,extract in representations:
        print(name,flush=True)
        matrix,_=extract_matrix(directory,events,hashes,extract,range(len(events)))
        originals[name]=fit_original(matrix,events,prior["results"][name])
    results={};geometry=None
    for name,extract in representations:
        models,original,test,targets=originals[name]
        variants={};stats={}
        for side in ("bottom","top"):
            print(name,side,flush=True)
            variants[side],stats[side]=extract_matrix(directory,events,hashes,extract,np.flatnonzero(test),side)
            if variants[side].shape!=(int(test.sum()),prior["results"][name]["feature_dimension"]):
                raise ValueError("Perturbed feature support differs")
        if stats["top"]["masked_pixels"]!=stats["bottom"]["masked_pixels"] or stats["top"]["image_pixels"]!=stats["bottom"]["image_pixels"]:
            raise AssertionError("Unequal intervention area")
        if geometry is not None and stats!=geometry:
            raise AssertionError("Model-specific input geometry")
        geometry=stats
        results[name]={}
        for arm,model,pred in zip(("far","near"),models,original):
            with threadpool_limits(limits=2):
                predictions={"original":pred,**{side:model.predict(x) for side,x in variants.items()}}
            comparisons={}
            for first,second in (("original","bottom"),("original","top"),("top","bottom")):
                a,b=predictions[first],predictions[second]
                row=compare(events,test,targets,a,b)
                row["prediction_disagreements"]=int((a!=b).sum())
                comparison=first+"_vs_"+second
                comparisons[comparison]=row
                if export_paired_inputs:
                    ids=np.flatnonzero(test)
                    export_paired_input(directory/"private-footer-paired-inputs"/name/arm/comparison,
                        [(events[i]["event"],str(events[i]["stratum"]),str(y),str(p),str(q))
                         for i,y,p,q in zip(ids,targets[test],a,b)])
            results[name][arm]=comparisons
    out={"protocol":"MOUNTAIN_ZEBRA_FOOTER_PROTOCOL.md","selection_sha256":SELECTION,
         "preflight_sha256":prior["preflight_sha256"],"review_sha256":review["review_sha256"],
         "original_metrics_sha256":hashlib.sha256(prior_path.read_bytes()).hexdigest(),
         "original_feature_digests_and_paired_reports_reproduced":True,
         "model":metadata,"versions":{"python":platform.python_version(),"numpy":np.__version__,
             "pillow":pillow_version,"sklearn":sklearn.__version__},
         "geometry":geometry,"results":results,"reference_metrics_agree":True}
    with (directory/"footer-results.json").open("x",encoding="utf-8") as f:
        json.dump(out,f,indent=2);f.write("\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--export-paired-inputs",action="store_true",help="Write explicit private local event truth and prediction CSVs")
    a=p.parse_args();evaluate(a.directory,a.export_paired_inputs)
