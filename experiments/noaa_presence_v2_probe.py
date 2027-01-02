"""Fixed generic presence model only on conflict-free prospective v2 groups."""
import argparse
from collections import Counter,defaultdict
import hashlib
import io
import json
from pathlib import Path
import numpy as np
from PIL import Image
from finder_audit.source_photo_dino_onnx import DinoOnnxEncoder
from finder_audit.source_photo_query_copy_guard import fingerprints
import noaa_presence_v2_conflicts as conflicts
import noaa_presence_v2_select as selection
import noaa_presence_v2_acquire as v2
import noaa_presence_probe as probe
import noaa_presence_duplicates as prior_model

def run(root,plan,old_plan,model_plan,batches,curated,graph_result,graph):
    if hashlib.sha256(model_plan.read_bytes()).hexdigest()!=prior_model.MODEL_PLAN:
        raise ValueError("Wrong fixed logistic model plan")
    established=json.loads(graph_result.read_text())
    if established["plan_sha256"]!=selection.PLAN or established["candidate_images"]!=358:
        raise ValueError("Wrong frozen graph result")
    quota=established["solver"]["quota"]
    if quota is None:
        return {"schema":"finder-noaa-presence-v2-probe-dev-v1","status":"insufficient_group_support",
                "training_performed":False,"scientific_validation":False,"species_validation":False}
    if type(quota) is not int or not 8<=quota<=11:raise ValueError("Invalid quota")
    raw=curated.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=established["private_curated_selection_sha256"]:
        raise ValueError("Wrong curated selection digest")
    obj=json.loads(raw)
    if obj["candidate_selection_sha256"]!=v2.EXPECTED_SELECTION or obj["plan_sha256"]!=selection.PLAN:
        raise ValueError("Wrong selection provenance")
    rows,paths,stored=conflicts.verified_inputs(root,plan,old_plan,batches)
    ordinals=obj["ordinals"]
    if ordinals!=sorted(set(ordinals)) or any(type(i) is not int or not 0<=i<len(rows) for i in ordinals):
        raise ValueError("Invalid selected ordinals")
    chosen=[rows[i] for i in ordinals]
    # Recheck the selected set only before any encoder features.
    hashed=[]
    for i in ordinals:
        media=paths[i].read_bytes()
        if hashlib.sha256(media).hexdigest()!=stored[i]["sha256"]:raise ValueError("Media changed")
        with Image.open(io.BytesIO(media)) as im:hashed.append(fingerprints(im.convert("RGB")))
    keys,groups,edges,invalid,_=conflicts.conflict_graph(chosen,[stored[i] for i in ordinals],hashed)
    counts=Counter(k[0] for k in keys)
    if len(counts)!=7 or set(counts.values())!={quota} or invalid or edges or len(ordinals)!=14*quota:
        raise ValueError("Curated conflict or quota check failed")
    parts=[];indexes=[]
    for split in ("development","calibration","held"):
        idx=[i for i in ordinals if rows[i]["split"]==split]
        indexes.append(idx);parts.append([rows[i] for i in idx])
    if [len({r["group"][0] for r in part}) for part in parts]!=[3,2,2]:
        raise ValueError("Wrong split location counts")
    enc=DinoOnnxEncoder.from_file(graph)
    def vecs(items):
        vectors=[]
        for i in items:
            raw=paths[i].read_bytes()
            if hashlib.sha256(raw).hexdigest()!=stored[i]["sha256"]:raise ValueError("Image changed")
            value=enc.descriptor(raw)
            if value.shape!=(384,) or not np.isfinite(value).all():raise ValueError("Bad feature")
            vectors.append(value.astype(np.float64))
        return np.stack(vectors)
    dev=vecs(indexes[0]);cal=vecs(indexes[1])
    y=[r["label"] for r in parts[0]]
    w,b,fit=probe.logistic(dev,y);cut,cal_bal=probe.threshold(cal@w+b,parts[1])
    md,mc,mh=probe.one_hot(parts[0],parts[1:]);mw,mb,mfit=probe.logistic(md,y)
    mcut,mcal=probe.threshold(mc@mw+mb,parts[1])
    # First access to held encoder embeddings after fit and thresholds fixed.
    held=vecs(indexes[2])
    metrics={"dino_logistic":probe.evaluate(parts[2],held@w+b,cut),
             "metadata_logistic":probe.evaluate(parts[2],mh@mw+mb,mcut),
             "constant_empty":probe.evaluate(parts[2],np.zeros(len(held)),1.),
             "constant_fish":probe.evaluate(parts[2],np.zeros(len(held)),0.)}
    def cut_repr(t):return float(t) if np.isfinite(t) else ("always_empty" if t>0 else "always_fish")
    return {"schema":"finder-noaa-presence-v2-probe-dev-v1","status":"exploratory_only",
            "plan_sha256":selection.PLAN,"candidate_selection_sha256":v2.EXPECTED_SELECTION,
            "curated_selection_sha256":established["private_curated_selection_sha256"],"quota":quota,
            "dino_fit":fit,"metadata_fit":mfit,"dino_calibration_macro_balanced_accuracy":cal_bal,
            "metadata_calibration_macro_balanced_accuracy":mcal,"dino_threshold":cut_repr(cut),
            "metadata_threshold":cut_repr(mcut),"held_results":metrics,
            "selected_conflict_recheck":True,"crab_control_in_v2":False,"prior_v1_images_used":False,
            "selection_could_favor_distinctive_images":True,"independence_certified":False,
            "scientific_validation":False,"training_performed":True,"training_scope":"generic_presence_probe_not_species",
            "species_validation":False,"brazilian_independent_validation":False,"production_gate":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","plan","old_plan","model_plan","batches","curated","graph_result","graph"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.root,a.plan,a.old_plan,a.model_plan,a.batches,a.curated,a.graph_result,a.graph),sort_keys=True,indent=2,allow_nan=False))
