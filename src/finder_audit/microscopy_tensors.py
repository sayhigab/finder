"""Explicit, bounded local multichannel tensor preparation, without inference."""
from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct

import numpy as np

from . import microscopy_tiffs as tiffs
from .microscopy_sites import SPLITS
from .provenance import stable_digest

MAX_CONTRACT_BYTES = 64 * 1024
MAX_TENSOR_BYTES = 256 * 1024**2


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate key in microscopy tensor contract")
        result[key] = value
    return result


@dataclass(frozen=True)
class TensorContract:
    height: int
    width: int
    channels: tuple[tuple[str, int, str], ...]

    @classmethod
    def load(cls, path):
        with Path(path).open("rb") as f:
            raw = f.read(MAX_CONTRACT_BYTES+1)
        if len(raw)>MAX_CONTRACT_BYTES:
            raise ValueError("Microscopy tensor contract exceeds 64 KiB")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_keys)
        if (not isinstance(data, dict) or set(data)!={"schema_version","layout","dtype","height","width","channels"}
                or type(data["schema_version"]) is not int or data["schema_version"]!=1
                or data["layout"]!="NCHW" or data["dtype"]!="float32"):
            raise ValueError("Contract requires version 1, NCHW float32, explicit height, width and ordered channels")
        height,width = data["height"],data["width"]
        if (type(height) is not int or type(width) is not int or min(height,width)<1
                or height*width>tiffs.MAX_PIXELS):
            raise ValueError("Invalid explicit tensor dimensions")
        channels=data["channels"]
        if not isinstance(channels,list) or not 1<=len(channels)<=64:
            raise ValueError("Declare 1–64 ordered channels")
        if height*width*len(channels)*4>MAX_TENSOR_BYTES:
            raise ValueError("Contract exceeds per-site tensor byte budget")
        seen=set()
        result=[]
        for row in channels:
            if not isinstance(row,dict) or set(row)!={"channel_id","bit_depth","scale"}:
                raise ValueError("Each channel requires channel_id, bit_depth and scale")
            ch,bits,scale=row["channel_id"],row["bit_depth"],row["scale"]
            if (not isinstance(ch,str) or not ch or len(ch)>256 or ch.strip()!=ch
                    or any(ord(c)<32 or ord(c)==127 for c in ch) or ch in seen):
                raise ValueError("Channel identifiers must be unique explicit strings")
            if type(bits) is not int or bits not in (8,16) or scale not in ("raw_counts","full_range"):
                raise ValueError("Only explicit unsigned 8/16-bit and raw_counts/full_range scaling supported")
            seen.add(ch)
            result.append((ch,bits,scale))
        return cls(height,width,tuple(result)),hashlib.sha256(raw).hexdigest()


@dataclass
class TensorSample:
    """Private in-memory sample. Identifiers are never part of aggregate report."""
    site_key: tuple[str,str,str,str]
    split: str
    tensor: np.ndarray
    input_digest: str
    tensor_digest: str
    file_bytes: int


def tensor_digest(tensor):
    canonical = np.ascontiguousarray(tensor,dtype="<f4")
    h=hashlib.sha256(struct.pack(">QQQQ",*canonical.shape))
    h.update(memoryview(canonical).cast("B"))
    return h.hexdigest()


def open_microscopy_tensors(manifest, contract_path, image_root, *, max_sites=None):
    """Return contract and input hashes, plus a bounded, single-pass site iterator.

    Sites are ordered lexically by the four explicit IDs, channels by the
    contract, never file name or manifest row order. Caller must keep the local
    input tree stable while reading. No tensor is saved or handed to a model.
    """
    contract,contract_hash=TensorContract.load(contract_path)
    manifest_hash,bindings,well_splits=tiffs.validated_bindings(manifest,image_root)
    sites=defaultdict(dict)
    for key,channel,split,path in bindings:
        sites[key][channel]=path
    if max_sites is not None and len(sites)>max_sites:
        raise ValueError("Selected sites exceed site budget")
    expected={ch for ch,bits,scale in contract.channels}
    for members in sites.values():
        if set(members)!=expected:
            raise ValueError("Every selected site must have exactly the contract's channels; no fill or drop")
    pixels=contract.height*contract.width*len(contract.channels)*len(sites)
    if pixels>tiffs.MAX_TOTAL_PIXELS:
        raise ValueError("Selected sites exceed total pixel budget")
    def samples():
        total=0
        seen_inodes=set()
        for key,members in sorted(sites.items()):
            tensor=np.empty((1,len(contract.channels),contract.height,contract.width),dtype=np.float32)
            source=[]
            file_bytes=0
            for i,(ch,bits,scale) in enumerate(contract.channels):
                raw=tiffs.read_tiff_bytes(members[ch],tiffs.MAX_TOTAL_BYTES-total,seen_inodes)
                total+=len(raw)
                file_bytes+=len(raw)
                pixels=tiffs.decode_tiff(raw,contract.height*contract.width)
                if pixels.shape!=(contract.height,contract.width) or pixels.dtype.itemsize*8!=bits:
                    raise ValueError("Channel shape or bit depth differs from explicit contract; no conversion")
                source.append([hashlib.sha256(raw).hexdigest(),tiffs.pixel_digest(pixels)])
                view=tensor[0,i]
                # Every uint8/uint16 integer is exactly representable in float32.
                view[:]=pixels
                if scale=="full_range":
                    np.divide(view,np.float32((1<<bits)-1),out=view)
            yield TensorSample(key,well_splits[key[1:3]],tensor,stable_digest(source),
                               tensor_digest(tensor),file_bytes)
    return contract,{"metadata":manifest_hash,"contract":contract_hash},samples()


def audit_microscopy_tensors(manifest, contract_path, image_root):
    contract,hashes,samples=open_microscopy_tensors(manifest,contract_path,image_root)
    by_split=defaultdict(Counter)
    wells=defaultdict(set)
    tensors=defaultdict(Counter)
    records=[]
    for sample in samples:
        split=sample.split
        wells[split].add(sample.site_key[1:3])
        by_split[split]["prepared_sites"]+=1
        by_split[split]["decoded_tiffs"]+=len(contract.channels)
        by_split[split]["tensor_values"]+=sample.tensor.size
        by_split[split]["total_file_bytes"]+=sample.file_bytes
        by_split[split]["total_tensor_bytes"]+=sample.tensor.nbytes
        tensors[sample.tensor_digest][split]+=1
        records.append([sample.input_digest,sample.tensor_digest])
    summary={split:{"well_records":len(wells[split]),**{k:by_split[split][k] for k in
                ("prepared_sites","decoded_tiffs","tensor_values","total_file_bytes","total_tensor_bytes")}} for split in SPLITS}
    counts={k:sum(s[k] for s in summary.values()) for k in summary["train"]}
    repeats=[group for group in tensors.values() if sum(group.values())>1]
    return {"schema_version":1,"dataset_format":"Microscopy tensors","scope":"selected_local_tiff_tensor_contract",
            "source_sha256":{**hashes,"ordered_input_tensor_digests":stable_digest(records)},
            "counts":{**counts,"expected_channel_count":len(contract.channels),
                      "eight_bit_channels":sum(bits==8 for ch,bits,scale in contract.channels),
                      "sixteen_bit_channels":sum(bits==16 for ch,bits,scale in contract.channels),
                      "raw_count_channels":sum(scale=="raw_counts" for ch,bits,scale in contract.channels),
                      "full_range_channels":sum(scale=="full_range" for ch,bits,scale in contract.channels),
                      "tensor_height":contract.height,"tensor_width":contract.width,
                      "repeated_tensor_groups":len(repeats),
                      "cross_split_tensor_groups":sum(len(group)>1 for group in repeats)},
            "layout":"NCHW","dtype":"float32","split_plan":{"assignment_scope":"selected_wells","split_summary":summary},
            "limitations":["No resize, RGB conversion, clipping, missing-channel fill or learned normalization is performed.",
                           "Full-range scaling uses the declared unsigned bit range, not measured image extrema or split statistics.",
                           "Contract agreement is not optical registration, model-specific preprocessing validation or biological independence.",
                           "No image tensors, IDs, paths, individual hashes or model outputs are exported."]}
