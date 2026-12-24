"""Locked, tiny CPJUMP1 plate-held-out cell-line baseline; see protocol."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import numpy as np
from cpjump1_wells import prepare
from cpjump1_sites import WELLS_SHA, write_csv

ROOT="cpg0000-jump-pilot/source_4/images/2020_11_04_CPJUMP1/images/"
BUCKET="https://cellpainting-gallery.s3.amazonaws.com/"
LABELS=("A549","U2OS")
WELLS=("B03","F09","K16","O22")
CHANNELS=("2","5")
MAX_FILE=8*1024**2
MAX_TOTAL=384*1024**2
TOL=1e-5


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(path,data):
    path.write_text(json.dumps(data,indent=2,sort_keys=True)+"\n",encoding="utf-8")


def read_url(url,maximum):
    with urllib.request.urlopen(url,timeout=60) as response:
        if not response.geturl().startswith(BUCKET):
            raise ValueError("Unexpected source redirect")
        raw=response.read(maximum+1)
    if len(raw)>maximum:
        raise ValueError("Object exceeds byte cap")
    return raw


def list_objects(prefix,delimiter=None):
    q={"list-type":"2","prefix":prefix,"max-keys":"1000"}
    if delimiter: q["delimiter"]=delimiter
    raw=read_url(BUCKET+"?"+urllib.parse.urlencode(q),2_000_000)
    xml=ET.fromstring(raw)
    if xml.findtext("{*}Prefix")!=prefix or xml.findtext("{*}IsTruncated")!="false":
        raise ValueError("Incomplete or incorrect listing")
    return xml


def lock(directory):
    if (directory/"selection-lock.json").exists(): raise ValueError("Selection already locked; use a new directory to reproduce")
    wells=directory/"wells.csv"
    if not wells.exists(): prepare(directory/"source",wells)
    if digest(wells)!=WELLS_SHA: raise ValueError("Pinned metadata differs")
    with wells.open(newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
    selected=defaultdict(set)
    for r in rows:
        if r["batch_id"]=="2020_11_04_CPJUMP1" and r["batch_status"]=="known" and r["modality"]=="Compound" and r["timepoint"]=="24":
            selected[r["cell_line"]].add(r["plate_id"])
    if set(selected)!=set(LABELS) or any(len(p)!=4 for p in selected.values()):
        raise ValueError("Locked cohort changed")
    mapping={(r["plate_id"],r["well_id"]):r["cell_line"] for r in rows}
    manifest=[]; objects=[]; labels=[]
    for label in LABELS:
        for i,plate in enumerate(sorted(selected[label])):
            split="train" if i<2 else "test"
            prefixes=list_objects(ROOT+plate,"/").findall("{*}CommonPrefixes/{*}Prefix")
            if len(prefixes)!=1: raise ValueError("Acquisition not unique")
            prefix=prefixes[0].text
            acquisition=prefix.removeprefix(ROOT).rstrip("/")
            for well in WELLS:
                if mapping[plate,well]!=label: raise ValueError("Unexpected well label")
                labels.append((acquisition,plate,well,"01",split,label))
                stem=f"r{ord(well[0])-64:02d}c{well[1:]}f01p01-ch"
                entries=list_objects(prefix+"Images/"+stem).findall("{*}Contents")
                by_key={x.findtext("{*}Key"):int(x.findtext("{*}Size")) for x in entries}
                if len(by_key)!=len(entries): raise ValueError("Duplicate key")
                for ch in CHANNELS:
                    key=prefix+"Images/"+stem+ch+"sk1fk1fl1.tiff"
                    size=by_key[key]
                    if not 0<size<=MAX_FILE: raise ValueError("Unexpected size")
                    name=f"sample-{len(objects)+1:02d}.tiff"
                    objects.append({"key":key,"size":size,"image":name})
                    manifest.append((acquisition,plate,well,"01",ch,split,name))
    if len(objects)!=64 or len(labels)!=32 or sum(x["size"] for x in objects)>MAX_TOTAL: raise ValueError("Cohort budget differs")
    write_csv(directory/"manifest.csv",("acquisition_id","plate_id","well_id","site_id","channel_id","split","image"),manifest)
    write_csv(directory/"labels.csv",("acquisition_id","plate_id","well_id","site_id","split","label"),labels)
    save_json(directory/"objects.json",objects)
    save_json(directory/"contract.json",{"schema_version":1,"layout":"NCHW","dtype":"float32","height":1080,"width":1080,
              "channels":[{"channel_id":ch,"bit_depth":16,"scale":"full_range"} for ch in CHANNELS]})
    seal(directory)
    print("Locked objects:",len(objects),"bytes:",sum(x["size"] for x in objects),flush=True)


LOCK_FILES=("wells.csv","manifest.csv","labels.csv","objects.json","contract.json")


def seal(directory):
    """Record manifest and object selection fingerprints before fetching bytes."""
    path=directory/"selection-lock.json"
    expected={name:digest(directory/name) for name in LOCK_FILES}
    if path.exists():
        if json.loads(path.read_text())!=expected: raise ValueError("Selection lock changed")
    else:
        save_json(path,expected)


def check_lock(directory):
    path=directory/"selection-lock.json"
    if not path.is_file(): raise ValueError("Selection lock is required before image access")
    seal(directory)


def fetch(directory):
    check_lock(directory)
    objects=json.loads((directory/"objects.json").read_text())
    if len(objects)!=64 or sum(x["size"] for x in objects)>MAX_TOTAL: raise ValueError("Incorrect object list")
    local=directory/"local";local.mkdir(exist_ok=True)
    hashes=[]
    def download(pair):
        i,obj=pair
        name=f"sample-{i+1:02d}.tiff"
        if obj["image"]!=name or not obj["key"].startswith(ROOT) or not 0<obj["size"]<=MAX_FILE:
            raise ValueError("Incorrect lock row")
        path=local/name
        if not path.exists():
            raw=read_url(BUCKET+urllib.parse.quote(obj["key"],safe="/"),obj["size"])
            if len(raw)!=obj["size"]: raise ValueError("Downloaded size differs")
            path.write_bytes(raw)
        if path.stat().st_size!=obj["size"]: raise ValueError("Local file changed size")
        return digest(path)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for h in pool.map(download,enumerate(objects)):
            hashes.append(h)
            if len(hashes)%8==0: print("Fetched",len(hashes),flush=True)
    hash_path=directory/"byte-hashes.json"
    if hash_path.exists() and json.loads(hash_path.read_text())!=hashes:
        raise ValueError("Previously downloaded byte hashes differ")
    save_json(hash_path,hashes)


def train(directory):
    check_lock(directory)
    import tifffile
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    import onnx
    from onnx import helper,numpy_helper,TensorProto
    from finder_audit.microscopy_tensors import open_microscopy_tensors
    from finder_audit.microscopy_onnx import MicroscopyModelConfig,open_microscopy_onnx
    from finder_audit.microscopy_ablation import audit_microscopy_ablation
    from finder_audit.provenance import stable_digest
    manifest=directory/"manifest.csv"; contract=directory/"contract.json"; local=directory/"local"
    expected_hashes=json.loads((directory/"byte-hashes.json").read_text())
    by_site=defaultdict(dict); pixel_splits=defaultdict(set)
    with manifest.open(newline="",encoding="utf-8") as f: rows=list(csv.DictReader(f))
    for r,h in zip(rows,expected_hashes,strict=True):
        path=local/r["image"]
        if digest(path)!=h: raise ValueError("Image bytes changed")
        a=tifffile.imread(path)
        if a.dtype.kind!="u" or a.dtype.itemsize!=2 or a.shape!=(1080,1080): raise ValueError("Unexpected TIFF")
        d=hashlib.sha256(a.astype("<u2").tobytes()).hexdigest()
        pixel_splits[d].add(r["split"])
        k=tuple(r[x] for x in ("acquisition_id","plate_id","well_id","site_id"))
        by_site[k][r["channel_id"]]=float((a.astype(np.float64)/65535).astype(np.float32).mean(dtype=np.float64))
    if any(len(v)>1 for v in pixel_splits.values()): raise ValueError("Exact cross-partition pixel duplicate")
    with (directory/"labels.csv").open(newline="",encoding="utf-8") as f:
        labels={tuple(r[k] for k in ("acquisition_id","plate_id","well_id","site_id")):(r["split"],LABELS.index(r["label"])) for r in csv.DictReader(f)}
    keys=sorted(labels)
    assert set(keys)==set(by_site) and len(keys)==32
    X=np.array([[by_site[k][ch] for ch in CHANNELS] for k in keys],dtype=np.float64)
    y=np.array([labels[k][1] for k in keys]); tr=np.array([labels[k][0]=="train" for k in keys])
    assert sum(tr)==16 and np.bincount(y[tr]).tolist()==np.bincount(y[~tr]).tolist()==[8,8]
    scaler=StandardScaler().fit(X[tr])
    if np.any(scaler.var_==0): raise ValueError("Constant train feature")
    clf=LogisticRegression(C=1,solver="lbfgs",max_iter=1000,tol=1e-8).fit(scaler.transform(X[tr]),y[tr])
    if clf.n_iter_[0]>=1000: raise ValueError("Optimizer did not converge")
    weights=(clf.coef_[0]/scaler.scale_).reshape(2,1)
    bias=np.array([clf.intercept_[0]-scaler.mean_@weights[:,0]],np.float64)
    x=helper.make_tensor_value_info("x",TensorProto.FLOAT,[1,2,1080,1080])
    out=helper.make_tensor_value_info("y",TensorProto.FLOAT,[1,2])
    nodes=[helper.make_node("Cast",["x"],["double"],to=TensorProto.DOUBLE),
           helper.make_node("ReduceMean",["double"],["mean"],axes=[2,3],keepdims=0),
           helper.make_node("MatMul",["mean","w"],["linear"]),
           helper.make_node("Add",["linear","b"],["logit"]),
           helper.make_node("Concat",["zero","logit"],["logits"],axis=1),
           helper.make_node("Cast",["logits"],["y"],to=TensorProto.FLOAT)]
    graph=helper.make_graph(nodes,"trained_cellline_baseline",[x],[out],
             [numpy_helper.from_array(a,name=n) for a,n in ((weights,"w"),(bias,"b"),(np.zeros((1,1),np.float64),"zero"))])
    model=helper.make_model(graph,opset_imports=[helper.make_opsetid("",13)],ir_version=8)
    onnx.checker.check_model(model)
    (directory/"model.onnx").write_bytes(model.SerializeToString())
    save_json(directory/"config.json",{"schema_version":1,"tensor_contract_sha256":digest(contract),"labels":list(LABELS),"output":"logits"})
    save_json(directory/"baseline.json",{"schema_version":1,"tensor_contract_sha256":digest(contract),"repeat_abs_tolerance":1e-6,
              "channels":[{"channel_id":ch,"raw_value":0} for ch in CHANNELS]})
    spec,hashes,items=open_microscopy_tensors(manifest,contract,local)
    config,_=MicroscopyModelConfig.load(directory/"config.json")
    predict,_=open_microscopy_onnx(directory/"model.onnx",spec,hashes["contract"],config,trusted=True)
    baseline_errors=[]; ablation_errors=[]; pred={}; ablation=defaultdict(list)
    for item in items:
        k=item.site_key
        assert item.split==labels[k][0]
        features=np.array([[by_site[k][ch] for ch in CHANNELS]])
        reference=clf.predict_proba(scaler.transform(features))[0]
        label,_,scores=predict(item.tensor)
        vector=np.array([scores[c] for c in LABELS])
        baseline_errors.extend(abs(vector-reference))
        target=LABELS.index(label)
        assert target==int(np.argmax(reference))
        pred[k]=target
        for i,ch in enumerate(CHANNELS):
            modified=features.copy();modified[0,i]=0
            expected=reference[target]-clf.predict_proba(scaler.transform(modified))[0,target]
            variant=item.tensor.copy();variant[0,i].fill(0)
            top,_,other=predict(variant)
            observed=vector[target]-other[label]
            ablation_errors.append(abs(observed-expected))
            ablation[item.split,i].append((observed,top!=label,bool(np.all(item.tensor[0,i]==0))))
    assert len(baseline_errors)==len(ablation_errors)==64
    assert max(baseline_errors)<TOL and max(ablation_errors)<TOL
    report=audit_microscopy_ablation(manifest,contract,local,directory/"model.onnx",directory/"config.json",directory/"baseline.json",trusted=True,max_inferences=128)
    for split in ("train","test"):
        for i in range(2):
            measured=ablation[split,i]; actual=report["channel_summary"][split][i]
            assert len(measured)==actual["paired_sites"]==16
            assert abs(np.mean([v[0] for v in measured])-actual["site_mean_drop_fraction"])<TOL
            assert sum(v[1] for v in measured)==actual["top_class_changes"]
            assert sum(v[2] for v in measured)==actual["unchanged_input_sites"]
    results={}
    for split in ("train","test"):
        conf=np.zeros((2,2),dtype=int); plates=defaultdict(list)
        for k in keys:
            if labels[k][0]==split:
                label=labels[k][1];conf[label,pred[k]]+=1;plates[k[1]].append(pred[k]==label)
        results[split]={"confusion":conf.tolist(),"correct":int(np.trace(conf)),"sites":int(conf.sum()),
                        "plates":len(plates),"plate_mean_accuracy":float(np.mean([np.mean(v) for v in plates.values()])),
                        "channel_stats":report["channel_summary"][split]}
    save_json(directory/"reference.json",{"results":results,"max_probability_error":float(max(baseline_errors)),
              "max_paired_drop_error":float(max(ablation_errors)),"onnx_sha256":digest(directory/"model.onnx"),
              "manifest_sha256":digest(manifest),"objects_sha256":digest(directory/"objects.json"),
              "ordered_byte_hash_digest":stable_digest(expected_hashes),"ablation_report_source":report["source_sha256"],
              "unique_decoded_channel_images":len(pixel_splits),"inferences":report["counts"]["inference_calls"]})
    print((directory/"reference.json").read_text())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("lock","seal","fetch","train"))
    p.add_argument("--directory",required=True,type=Path)
    a=p.parse_args()
    {"lock":lock,"seal":seal,"fetch":fetch,"train":train}[a.stage](a.directory)
