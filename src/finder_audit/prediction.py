"""Backwards-compatible predictor contract with optional multiclass probabilities."""
from collections.abc import Mapping
import math

def normalize_prediction(value):
    if not isinstance(value,(tuple,list)) or len(value) not in (2,3):
        raise ValueError("Predictor must return (label, confidence) or (label, confidence, class_probabilities)")
    label, confidence=value[:2]
    confidence=float(confidence)
    if not isinstance(label,str) or not label or not math.isfinite(confidence) or not 0<=confidence<=1:
        raise ValueError("Predictor returned invalid label or confidence")
    prediction={"label":label,"confidence":confidence}
    if len(value)==3:
        scores=value[2]
        if not isinstance(scores,Mapping) or not scores:
            raise ValueError("Class probabilities must be a nonempty mapping")
        if any(not isinstance(k,str) or not k for k in scores):
            raise ValueError("Class probability labels must be nonempty strings")
        scores={k:float(v) for k,v in scores.items()}
        if any(not math.isfinite(v) or not 0<=v<=1 for v in scores.values()):
            raise ValueError("Class probability out of range")
        if not math.isclose(sum(scores.values()),1,rel_tol=0,abs_tol=1e-5):
            raise ValueError("Multiclass probabilities must sum to one")
        if label not in scores or not math.isclose(scores[label],confidence,rel_tol=0,abs_tol=1e-5) or confidence+1e-5<max(scores.values()):
            raise ValueError("Predicted label/confidence disagrees with class probabilities")
        prediction["class_probabilities"]=scores
    return prediction

def fixed_target_drop(rows,variant):
    """Compare the same ground-truth class's score in matched original/masked inputs."""
    drops=[]
    for row in rows:
        orig=row["predictions"]["original"].get("class_probabilities")
        perturbed=row["predictions"][variant].get("class_probabilities")
        target=row["label"]
        if orig is not None and perturbed is not None and orig.keys()==perturbed.keys() and target in orig:
            drops.append(orig[target]-perturbed[target])
    return {"n":len(drops),"mean_drop":sum(drops)/len(drops) if drops else None}
