"""Independent paired numerical check of the fixed, untrained ONNX fixture."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import struct

import numpy as np

MANIFEST_SHA="be210430f777863ed42b5aa76687225c081b127bb48c146a1e5236a28a78660a"
CONTRACT_SHA="8ccaa3dfb70d648dc1f202647119fb81e6f46936b0209df46eca2ebcc38a2d23"
MODEL_SHA="027d0be5fae95b0d7b4db705038c7e86c8a9db4fa306ea171f114590e0f39064"
CONFIG_SHA="d2247f05bdf972cd898bb745d4f97ea90816d93a3e89ae29a40e172a64d9d727"
INPUT_FINGERPRINT="f2a3b09165cc89c9fb35fbd0d69cb2d4a40f257226b9c1a459816c8f0d9f1826"
TOLERANCE=1e-5


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stable(data):
    return digest(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())


def baseline():
    return {"schema_version":1,"tensor_contract_sha256":CONTRACT_SHA,"repeat_abs_tolerance":1e-6,
            "channels":[{"channel_id":str(i),"raw_value":0} for i in range(1,9)]}


def verify(sample,contract,fixture,baseline_path,report):
    import tifffile
    import imagecodecs
    import onnxruntime as ort
    for path,sha in ((sample/"manifest.csv",MANIFEST_SHA),(contract,CONTRACT_SHA),
                     (fixture/"fixture.onnx",MODEL_SHA),(fixture/"config.json",CONFIG_SHA)):
        if digest(path.read_bytes())!=sha: raise ValueError("Pinned fixture inputs changed")
    if json.loads(baseline_path.read_text())!=baseline(): raise ValueError("Unexpected fixed baseline")
    with (sample/"manifest.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    sites={}
    for row in rows:
        file=sample/"local"/row["image"]
        raw=file.read_bytes()
        array=tifffile.imread(file)
        assert array.shape==(1080,1080) and array.dtype.kind=="u" and array.dtype.itemsize==2
        ph=digest(struct.pack(">QQB",1080,1080,16)+array.astype("<u2").tobytes())
        key=tuple(row[k] for k in ("acquisition_id","plate_id","well_id","site_id"))
        sites.setdefault(key,{})[row["channel_id"]]=([digest(raw),ph],
                                                     (array.astype(np.float64)/65535).astype(np.float32))
    ort.disable_telemetry_events()
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    session=ort.InferenceSession((fixture/"fixture.onnx").read_bytes(),sess_options=opts,providers=["CPUExecutionProvider"])
    w=np.array([[(i+1)/32,-(8-i)/32] for i in range(8)],dtype=np.float64)
    def analytic(means):
        logits=means@w
        ex=[math.exp(float(x-logits.max())) for x in logits]
        return np.array([x/sum(ex) for x in ex])
    def runtime(tensor):
        logits=session.run(["y"],{"x":tensor})[0][0].astype(np.float64)
        scores=np.exp(logits-logits.max())
        return scores/scores.sum()
    results=[[] for _ in range(8)]
    traced=[]
    tensor_trace=[]
    max_error=0.0
    compare_count=0
    for key,channels in sorted(sites.items()):
        ordered=[channels[str(i)] for i in range(1,9)]
        tensor=np.stack([x[1] for x in ordered])[None]
        means=tensor.mean(axis=(2,3),dtype=np.float64)[0]
        expected=analytic(means)
        original=runtime(tensor)
        repeat=runtime(tensor)
        np.testing.assert_array_equal(original,repeat)
        np.testing.assert_allclose(original,expected,rtol=0,atol=TOLERANCE)
        target=int(original.argmax())
        assert target==int(expected.argmax())
        variant_hashes=[]
        for i in range(8):
            altered=tensor.copy()
            noop=bool(np.all(altered[0,i]==0))
            altered[0,i]=0
            actual=runtime(altered)
            new_means=means.copy();new_means[i]=0
            reference=analytic(new_means)
            drop=float(original[target]-actual[target])
            expected_drop=float(expected[target]-reference[target])
            max_error=max(max_error,abs(drop-expected_drop))
            assert abs(drop-expected_drop)<=TOLERANCE
            compare_count+=1
            results[i].append((drop,int(actual.argmax())!=target,noop))
            variant_hashes.append(stable(list(actual)))
        input_digest=stable([x[0] for x in ordered])
        tensor_digest=digest(struct.pack(">QQQQ",1,8,1080,1080)+tensor.astype("<f4",copy=False).tobytes())
        tensor_trace.append([input_digest,tensor_digest])
        traced.append([input_digest,tensor_digest,target,stable(list(original)),stable(list(repeat)),variant_hashes])
    assert len(sites)==2 and compare_count==16 and stable(tensor_trace)==INPUT_FINGERPRINT
    r=json.loads(report.read_text())
    assert r["source_sha256"]=={"metadata":MANIFEST_SHA,"contract":CONTRACT_SHA,"model":MODEL_SHA,
             "model_config":CONFIG_SHA,"baseline":digest(baseline_path.read_bytes()),
             "ordered_input_ablation_digests":stable(traced)}
    for key,value in {"checked_sites":2,"well_records":2,"calls_per_site":10,"inference_calls":20,
                      "max_repeat_drift_fraction":0.0,"max_inferences":20}.items():
        assert r["counts"][key]==value,key
    for i,rows in enumerate(results):
        actual=r["channel_summary"]["all"][i]
        mean=math.fsum(x[0] for x in rows)/2
        expected={"channel_index":i+1,"baseline_raw_value":0,"paired_sites":2,"paired_wells":2,
                  "site_mean_drop_fraction":mean,"well_mean_drop_fraction":mean,
                  "site_mean_absolute_drop_fraction":math.fsum(abs(x[0]) for x in rows)/2,
                  "sites_drop_beyond_tolerance":sum(x[0]>1e-6 for x in rows),
                  "sites_gain_beyond_tolerance":sum(x[0]<-1e-6 for x in rows),
                  "top_class_changes":sum(x[1] for x in rows),"unchanged_input_sites":sum(x[2] for x in rows)}
        assert actual==expected and r["channel_summary"]["validation"][i]==expected
        assert r["channel_summary"]["train"][i]["site_mean_drop_fraction"] is None
        assert r["channel_summary"]["test"][i]["site_mean_drop_fraction"] is None
    print(json.dumps({"untrained_fixture_only":True,"reference_agrees":True,
        "independent_paired_drops_compared":compare_count,"max_absolute_drop_error":max_error,
        "absolute_tolerance":TOLERANCE,"onnxruntime":ort.__version__,
        "tifffile":tifffile.__version__,"imagecodecs":imagecodecs.__version__,
        "ordered_input_ablation_digests":stable(traced)},indent=2))


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    make=sub.add_parser("baseline")
    make.add_argument("--output",required=True,type=Path)
    check=sub.add_parser("verify")
    for name in ("sample","contract","fixture","baseline","report"):check.add_argument("--"+name,required=True,type=Path)
    args=p.parse_args()
    if args.command=="baseline":
        with args.output.open("x",encoding="utf-8") as f:f.write(json.dumps(baseline(),indent=2)+"\n")
    else:verify(args.sample,args.contract,args.fixture,args.baseline,args.report)


if __name__=="__main__":
    main()
