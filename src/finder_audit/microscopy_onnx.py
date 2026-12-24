"""Compatibility audit for explicitly trusted local multichannel ONNX classifiers."""
from collections import defaultdict, Counter
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

import numpy as np

from .microscopy_tensors import open_microscopy_tensors
from .microscopy_sites import SPLITS
from .model_adapters import _unique_keys, _check_onnx_shape, decode_classifier_output
from .provenance import stable_digest

MAX_MODEL_BYTES=256*1024**2
MAX_CONFIG_BYTES=64*1024
MAX_SITES=512


@dataclass(frozen=True)
class MicroscopyModelConfig:
    contract_sha256: str
    labels: tuple[str,...]
    output: str

    @classmethod
    def load(cls,path):
        with Path(path).open("rb") as f:
            raw=f.read(MAX_CONFIG_BYTES+1)
        if len(raw)>MAX_CONFIG_BYTES:
            raise ValueError("Microscopy model config exceeds 64 KiB")
        data=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_keys)
        if (not isinstance(data,dict) or set(data)!={"schema_version","tensor_contract_sha256","labels","output"}
                or type(data["schema_version"]) is not int or data["schema_version"]!=1):
            raise ValueError("Model config requires version 1, tensor contract fingerprint, labels and output")
        sha=data["tensor_contract_sha256"]
        if not isinstance(sha,str) or not re.fullmatch(r"[0-9a-f]{64}",sha):
            raise ValueError("Tensor contract fingerprint must be lowercase SHA-256")
        labels=data["labels"]
        if (not isinstance(labels,list) or not 2<=len(labels)<=4096 or any(
                not isinstance(v,str) or not v or len(v)>256 or v.strip()!=v
                or any(ord(c)<32 or ord(c)==127 for c in v) for v in labels)
                or len(set(labels))!=len(labels)):
            raise ValueError("Explicit unique model labels must contain 2–4096 strings")
        if data["output"] not in ("logits","probabilities"):
            raise ValueError("Model output must explicitly be logits or probabilities")
        return cls(sha,tuple(labels),data["output"]),hashlib.sha256(raw).hexdigest()


def _single_file_model(raw):
    """Inspect protobuf messages in memory; never load external initializer files."""
    try:
        import onnx
    except ImportError as error:
        raise RuntimeError('Install the microscopy ONNX extra: pip install "finder-vision-audit[microscopy-onnx]"') from error
    model=onnx.load_model_from_string(raw)
    # Walk all populated messages, including nested graphs, attributes,
    # sparse initializers, local functions and training graph metadata.
    stack=[model]
    while stack:
        message=stack.pop()
        if isinstance(message,onnx.TensorProto) and (
            message.data_location==onnx.TensorProto.EXTERNAL or len(message.external_data)
        ):
            raise ValueError("External ONNX tensor data is not supported; supply one self-contained model")
        for field,value in message.ListFields():
            if field.type==field.TYPE_MESSAGE:
                if (field.is_repeated if hasattr(field,"is_repeated") else field.label==field.LABEL_REPEATED):
                    stack.extend(value)
                else:
                    stack.append(value)


def open_microscopy_onnx(model_path, tensor_contract, contract_hash, config, *, trusted=False):
    """Return predictor on prepared float32 tensors, plus the actual model hash.

    The trusted flag is an explicit local-code trust boundary, not a sandbox.
    No extra model files, providers, custom shared libraries or resize are used.
    """
    if trusted is not True:
        raise ValueError("Explicit trust in the local ONNX model is required")
    if config.contract_sha256!=contract_hash:
        raise ValueError("Model config does not bind the exact supplied tensor contract")
    path=Path(model_path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("Select a regular local ONNX model file")
    with path.open("rb") as f:
        raw=f.read(MAX_MODEL_BYTES+1)
    if not raw or len(raw)>MAX_MODEL_BYTES:
        raise ValueError("ONNX model exceeds single-file 256 MiB budget")
    _single_file_model(raw)
    try:
        import onnxruntime as ort
    except ImportError as error:
        raise RuntimeError('Install the microscopy ONNX extra: pip install "finder-vision-audit[microscopy-onnx]"') from error
    ort.disable_telemetry_events()
    options=ort.SessionOptions()
    options.intra_op_num_threads=1
    options.inter_op_num_threads=1
    session=ort.InferenceSession(raw,sess_options=options,providers=["CPUExecutionProvider"])
    inputs,outputs=session.get_inputs(),session.get_outputs()
    shape=(1,len(tensor_contract.channels),tensor_contract.height,tensor_contract.width)
    if len(inputs)!=1 or len(outputs)!=1 or inputs[0].type!="tensor(float)":
        raise ValueError("ONNX model requires one float32 tensor input and one output")
    if outputs[0].type not in ("tensor(float)","tensor(double)","tensor(float16)"):
        raise ValueError("ONNX output must be a floating-point class tensor")
    _check_onnx_shape(inputs[0].shape,shape,"input")
    _check_onnx_shape(outputs[0].shape,(1,len(config.labels)),"output")
    def predict(tensor):
        if (not isinstance(tensor,np.ndarray) or tensor.shape!=shape or tensor.dtype!=np.float32
                or not tensor.flags.c_contiguous or not np.isfinite(tensor).all()):
            raise ValueError("Model requires prepared finite contiguous NCHW float32 tensor")
        result,=session.run([outputs[0].name],{inputs[0].name:tensor})
        return decode_classifier_output(result,config.labels,config.output)
    return predict,hashlib.sha256(raw).hexdigest()


def audit_microscopy_onnx(manifest, contract_path, image_root, model_path, model_config, *, trusted=False):
    if trusted is not True:
        raise ValueError("Explicit trust in the local ONNX model is required")
    config,config_hash=MicroscopyModelConfig.load(model_config)
    contract,hashes,samples=open_microscopy_tensors(manifest,contract_path,image_root,max_sites=MAX_SITES)
    predict,model_hash=open_microscopy_onnx(model_path,contract,hashes["contract"],config,trusted=trusted)
    per_split=defaultdict(Counter)
    wells=defaultdict(set)
    predicted=defaultdict(set)
    records=[]
    for sample in samples:
        label,confidence,scores=predict(sample.tensor)
        split=sample.split
        wells[split].add(sample.site_key[1:3])
        predicted[split].add(label)
        per_split[split]["checked_sites"]+=1
        per_split[split]["decoded_tiffs"]+=len(contract.channels)
        per_split[split]["exact_top_ties"]+=sum(v==confidence for v in scores.values())>1
        records.append([sample.input_digest,sample.tensor_digest,[scores[x] for x in config.labels]])
    summary={split:{"well_records":len(wells[split]),"predicted_class_count":len(predicted[split]),
                     **{key:per_split[split][key] for key in ("checked_sites","decoded_tiffs","exact_top_ties")}}
             for split in SPLITS}
    counts={key:sum(s[key] for s in summary.values()) for key in ("well_records","checked_sites","decoded_tiffs","exact_top_ties")}
    return {"schema_version":1,"dataset_format":"Microscopy ONNX","scope":"local_classifier_output_compatibility",
            "source_sha256":{**hashes,"model":model_hash,"model_config":config_hash,
                             "ordered_input_prediction_digests":stable_digest(records)},
            "counts":{**counts,"expected_channel_count":len(contract.channels),"configured_class_count":len(config.labels),
                      "predicted_class_count":len(set().union(*predicted.values()))},
            "split_plan":{"assignment_scope":"selected_wells","split_summary":summary},
            "limitations":["A trusted explicit local model returned valid class distributions. No ground-truth labels were supplied.",
                           "Predicted class diversity and exact top-score ties are compatibility diagnostics, not accuracy or calibration.",
                           "The declared tensor contract fingerprint binds ordering and scaling but cannot prove that a model was trained with them.",
                           "No labels, per-site scores, tensors, raw paths or individual hashes are exported. Numerical fingerprints may vary by runtime."]}
