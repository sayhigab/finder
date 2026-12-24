"""Paired single-channel replacement sensitivity on trusted local ONNX models.

The target is the original prediction, frozen for all variants. No ground
truth, causal effect, or biological interpretation is inferred.
"""
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from .microscopy_onnx import MicroscopyModelConfig, open_microscopy_onnx, MAX_SITES
from .microscopy_tensors import TensorContract, open_microscopy_tensors
from .microscopy_sites import SPLITS
from .model_adapters import _unique_keys
from .provenance import stable_digest

MAX_BASELINE_BYTES=64*1024
MAX_INFERENCES=20_000


def load_baseline(path,contract,contract_hash):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_BASELINE_BYTES+1)
    if len(raw)>MAX_BASELINE_BYTES:
        raise ValueError("Baseline contract exceeds 64 KiB")
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_keys)
    if (not isinstance(data,dict) or set(data)!={"schema_version","tensor_contract_sha256","repeat_abs_tolerance","channels"}
            or type(data["schema_version"]) is not int or data["schema_version"]!=1
            or data["tensor_contract_sha256"]!=contract_hash):
        raise ValueError("Baseline must bind the exact version-1 tensor contract")
    tolerance=data["repeat_abs_tolerance"]
    if type(tolerance) not in (float,int) or not 0<=tolerance<=0.001 or not math.isfinite(tolerance):
        raise ValueError("Repeat absolute probability tolerance must be in [0,0.001]")
    rows=data["channels"]
    if not isinstance(rows,list) or len(rows)!=len(contract.channels):
        raise ValueError("One baseline value for each ordered tensor channel is required")
    values=[]
    scaled=[]
    for row,(ch,bits,scale) in zip(rows,contract.channels):
        if not isinstance(row,dict) or set(row)!={"channel_id","raw_value"} or row["channel_id"]!=ch:
            raise ValueError("Baseline order and channel IDs must exactly match the tensor contract")
        value=row["raw_value"]
        if type(value) is not int or not 0<=value<1<<bits:
            raise ValueError("Baseline values must be unsigned integer counts at the declared bit depth")
        values.append(value)
        number=np.float32(value)
        if scale=="full_range":
            number=np.float32(number/np.float32((1<<bits)-1))
        scaled.append(number)
    return values,scaled,float(tolerance),hashlib.sha256(raw).hexdigest()


def _report_channel(rows,index,raw_value,tolerance):
    # Each row is a paired site outcome. A physical well may contain repeated
    # acquisitions/sites; weight its mean once in the well-balanced summary.
    wells=defaultdict(list)
    for well,drop,flip,noop in rows:
        wells[well].append(drop)
    drops=[row[1] for row in rows]
    site_mean=math.fsum(drops)/len(drops) if drops else None
    return {"channel_index":index+1,"baseline_raw_value":raw_value,"paired_sites":len(rows),
            "paired_wells":len(wells),"site_mean_drop_fraction":site_mean,
            "well_mean_drop_fraction":math.fsum(math.fsum(v)/len(v) for v in wells.values())/len(wells) if wells else None,
            "site_mean_absolute_drop_fraction":math.fsum(abs(v) for v in drops)/len(drops) if drops else None,
            "sites_drop_beyond_tolerance":sum(v>tolerance for v in drops),
            "sites_gain_beyond_tolerance":sum(v< -tolerance for v in drops),
            "top_class_changes":sum(row[2] for row in rows),"unchanged_input_sites":sum(row[3] for row in rows)}


def audit_microscopy_ablation(manifest,contract_path,image_root,model_path,model_config,baseline_path,
                              *,trusted=False,max_inferences=4096):
    if trusted is not True:
        raise ValueError("Explicit trust in the local ONNX model is required")
    if type(max_inferences) is not int or not 1<=max_inferences<=MAX_INFERENCES:
        raise ValueError("Inference budget must be between 1 and 20,000")
    contract,contract_hash=TensorContract.load(contract_path)
    raw_values,scaled,tolerance,baseline_hash=load_baseline(baseline_path,contract,contract_hash)
    calls_per_site=len(contract.channels)+2 # original, unchanged repeat, each channel once
    if max_inferences<calls_per_site:
        raise ValueError("Inference budget cannot cover one full paired site")
    checked,hashes,samples=open_microscopy_tensors(manifest,contract_path,image_root,
                                                  max_sites=min(MAX_SITES,max_inferences//calls_per_site))
    if checked!=contract or hashes["contract"]!=contract_hash:
        raise ValueError("Tensor contract changed during ablation setup")
    config,config_hash=MicroscopyModelConfig.load(model_config)
    predict,model_hash=open_microscopy_onnx(model_path,contract,hashes["contract"],config,trusted=True)
    by_split={s:[[] for _ in raw_values] for s in SPLITS}
    wells=defaultdict(set)
    counts_by_split=defaultdict(Counter)
    traces=[]
    max_drift=0.0
    for sample in samples:
        split=sample.split
        well=sample.site_key[1:3]
        wells[split].add(well)
        target,top,original=predict(sample.tensor)
        same_target,_,repeat=predict(sample.tensor)
        drift=max(abs(original[x]-repeat[x]) for x in config.labels)
        max_drift=max(max_drift,drift)
        if same_target!=target or drift>tolerance:
            raise ValueError("Unchanged repeat exceeded tolerance or changed top class; ablation not interpretable")
        counts_by_split[split]["checked_sites"]+=1
        counts_by_split[split]["exact_top_ties"]+=sum(v==top for v in original.values())>1
        counts_by_split[split]["inference_calls"]+=calls_per_site
        # Hash per-call vectors promptly; do not retain a matrix of individual scores.
        variants=[]
        # Reuse a single copy; restore the changed channel before each next variant.
        variant=sample.tensor.copy()
        for i,value in enumerate(scaled):
            source=sample.tensor[0,i]
            noop=bool(np.all(source==value))
            variant[0,i].fill(value)
            label,_,scores=predict(variant)
            if noop and (label!=target or max(abs(original[x]-scores[x]) for x in config.labels)>tolerance):
                raise ValueError("Unchanged channel replacement drifted beyond repeat tolerance or top class")
            drop=original[target]-scores[target]
            by_split[split][i].append((well,drop,label!=target,noop))
            variants.append(stable_digest([scores[x] for x in config.labels]))
            variant[0,i]=source
        traces.append([sample.input_digest,sample.tensor_digest,config.labels.index(target),
                       stable_digest([original[x] for x in config.labels]),
                       stable_digest([repeat[x] for x in config.labels]),variants])
    summary={s:{"well_records":len(wells[s]),**{key:counts_by_split[s][key] for key in
                ("checked_sites","exact_top_ties","inference_calls")}} for s in SPLITS}
    counts={key:sum(v[key] for v in summary.values()) for key in summary["train"]}
    channel_summary={s:[_report_channel(rows,i,raw_values[i],tolerance) for i,rows in enumerate(by_split[s])]
                     for s in SPLITS}
    channel_summary["all"]=[_report_channel([row for s in SPLITS for row in by_split[s][i]],i,value,tolerance)
                            for i,value in enumerate(raw_values)]
    return {"schema_version":1,"dataset_format":"Microscopy channel ablation","scope":"paired_original_top_class_sensitivity",
            "source_sha256":{**hashes,"model":model_hash,"model_config":config_hash,"baseline":baseline_hash,
                             "ordered_input_ablation_digests":stable_digest(traces)},
            "counts":{**counts,"expected_channel_count":len(raw_values),"configured_class_count":len(config.labels),
                      "max_inferences":max_inferences,"calls_per_site":calls_per_site,
                      "repeat_abs_tolerance_fraction":tolerance,"max_repeat_drift_fraction":max_drift},
            "channel_summary":channel_summary,
            "split_plan":{"assignment_scope":"selected_wells","split_summary":summary},
            "limitations":["Each channel is replaced separately by a declared constant in raw unsigned units, transformed by the exact input contract.",
                           "The fixed original top class is used for all variants; ties use the declared class order. No ground truth is used.",
                           "Unchanged repeats must agree within the declared probability tolerance and top class. This is not a proof of determinism.",
                           "Site- and well-balanced means are descriptive probability changes, not biological importance, accuracy, causal effects or independent replicates.",
                           "A constant baseline may be out of distribution; no per-site predictions, images, labels, raw identifiers or individual hashes are exported."]}
