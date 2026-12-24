"""Controlled, untrained ONNX numerical fixture on the fixed CPJUMP1 sample.

No biological label or real model is asserted. The graph simply takes spatial
means of eight full-range channels and applies an explicit linear map.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

MANIFEST_SHA="be210430f777863ed42b5aa76687225c081b127bb48c146a1e5236a28a78660a"
CONTRACT_SHA="8ccaa3dfb70d648dc1f202647119fb81e6f46936b0209df46eca2ebcc38a2d23"
INPUT_FINGERPRINT="f2a3b09165cc89c9fb35fbd0d69cb2d4a40f257226b9c1a459816c8f0d9f1826"
LABELS=("fixture-a","fixture-b")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stable(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()


def weights():
    return np.array([[(i+1)/32,-(8-i)/32] for i in range(8)],dtype=np.float32)


def build(contract,output):
    import onnx
    from onnx import helper,numpy_helper,TensorProto
    if digest(contract)!=CONTRACT_SHA: raise ValueError("Use the pinned full_range input contract")
    output.mkdir(parents=True,exist_ok=False)
    x=helper.make_tensor_value_info("x",TensorProto.FLOAT,[1,8,1080,1080])
    y=helper.make_tensor_value_info("y",TensorProto.FLOAT,[1,2])
    nodes=[helper.make_node("ReduceMean",["x"],["mean"],axes=[2,3],keepdims=0),
           helper.make_node("MatMul",["mean","weights"],["y"])]
    graph=helper.make_graph(nodes,"untrained_numeric_fixture",[x],[y],[numpy_helper.from_array(weights(),name="weights")])
    model=helper.make_model(graph,opset_imports=[helper.make_opsetid("",13)],ir_version=8)
    model.producer_name="Finder numerical fixture"
    onnx.checker.check_model(model)
    (output/"fixture.onnx").write_bytes(model.SerializeToString())
    (output/"config.json").write_text(json.dumps({"schema_version":1,"tensor_contract_sha256":CONTRACT_SHA,
                  "labels":list(LABELS),"output":"logits"},indent=2)+"\n",encoding="utf-8")
    print("Untrained graph created; no biological classes.")


def verify(sample,contract,fixture,report):
    import tifffile
    import imagecodecs
    import onnxruntime
    from finder_audit.microscopy_tensors import open_microscopy_tensors
    from finder_audit.microscopy_onnx import MicroscopyModelConfig,open_microscopy_onnx
    manifest=sample/"manifest.csv"
    if digest(manifest)!=MANIFEST_SHA or digest(contract)!=CONTRACT_SHA:
        raise ValueError("Pinned sample or contract differs")
    with manifest.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    by_site={}
    # Independently decode TIFF values and compute float64 spatial means
    # of the exact float32 full-range representation, without Finder's decoder.
    for row in rows:
        key=tuple(row[k] for k in ("acquisition_id","plate_id","well_id","site_id"))
        array=tifffile.imread(sample/"local"/row["image"])
        assert array.shape==(1080,1080) and array.dtype.kind=="u" and array.dtype.itemsize==2
        scaled=(array.astype(np.float64)/65535).astype(np.float32)
        by_site.setdefault(key,{})[row["channel_id"]]=float(scaled.mean(dtype=np.float64))
    spec,hashes,items=open_microscopy_tensors(manifest,contract,sample/"local")
    config,config_hash=MicroscopyModelConfig.load(fixture/"config.json")
    predict,model_hash=open_microscopy_onnx(fixture/"fixture.onnx",spec,hashes["contract"],config,trusted=True)
    records=[]
    tensor_trace=[]
    maximum=0.0
    count=0
    for item in items:
        means=np.array([by_site[item.site_key][str(i)] for i in range(1,9)],dtype=np.float64)
        logits=means@weights().astype(np.float64)
        expected=np.exp(logits-logits.max());expected/=expected.sum()
        label,confidence,scores=predict(item.tensor)
        actual=np.array([scores[k] for k in LABELS])
        maximum=max(maximum,float(np.max(np.abs(actual-expected))))
        np.testing.assert_allclose(actual,expected,rtol=0,atol=1e-5)
        count+=len(actual)
        tensor_trace.append([item.input_digest,item.tensor_digest])
        records.append([item.input_digest,item.tensor_digest,list(actual)])
    assert count==4 and stable(tensor_trace)==INPUT_FINGERPRINT
    r=json.loads(report.read_text())
    assert r["source_sha256"]=={"metadata":MANIFEST_SHA,"contract":CONTRACT_SHA,
        "model":model_hash,"model_config":config_hash,"ordered_input_prediction_digests":stable(records)}
    assert r["counts"]["checked_sites"]==2 and r["counts"]["configured_class_count"]==2
    print(json.dumps({"numerical_fixture_only":True,"reference_agrees":True,"compared_probability_values":count,
        "max_absolute_probability_error":maximum,"absolute_tolerance":1e-5,
        "onnxruntime":onnxruntime.__version__,"tifffile":tifffile.__version__,
        "imagecodecs":imagecodecs.__version__,"model_sha256":model_hash,
        "config_sha256":config_hash,"ordered_input_prediction_digests":stable(records)},indent=2))


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    make=sub.add_parser("build")
    make.add_argument("--contract",required=True,type=Path)
    make.add_argument("--output",required=True,type=Path)
    check=sub.add_parser("verify")
    for k in ("sample","contract","fixture","report"): check.add_argument("--"+k,required=True,type=Path)
    args=p.parse_args()
    if args.command=="build": build(args.contract,args.output)
    else: verify(args.sample,args.contract,args.fixture,args.report)


if __name__=="__main__":
    main()
