"""Repeat a fixed CPJUMP1 input-contract feasibility check without a classifier."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct

MANIFEST_SHA = "be210430f777863ed42b5aa76687225c081b127bb48c146a1e5236a28a78660a"
TIFF_FINGERPRINT = "0a21ea779b41eb2a9b7fb8a2cdc9780e287aa79159979533b87ba0a14ec00530"


def contract_for(scale):
    return {"schema_version":1,"layout":"NCHW","dtype":"float32","height":1080,"width":1080,
            "channels":[{"channel_id":str(i),"bit_depth":16,"scale":scale} for i in range(1,9)]}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def stable(data):
    return digest(json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())


def verify(sample, contract, report):
    # Independent reader and independent float64 division followed by float32
    # cast, rather than Finder's Pillow and float32 division path.
    import numpy as np
    import tifffile
    import imagecodecs
    raw=(sample/"manifest.csv").read_bytes()
    if digest(raw)!=MANIFEST_SHA: raise ValueError("Sample manifest changed")
    with (sample/"manifest.csv").open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    config=json.loads(contract.read_text())
    scale=config["channels"][0]["scale"]
    if scale not in ("raw_counts","full_range") or config!=contract_for(scale):
        raise ValueError("Unexpected fixed contract")
    input_pairs=[]
    sites={}
    over_255=0
    pixel_count=0
    total_bytes=0
    for row in rows:
        path=sample/"local"/row["image"]
        file=path.read_bytes()
        total_bytes+=len(file)
        with tifffile.TiffFile(path) as t:
            if len(t.pages)!=1: raise ValueError("Unexpected multi-page TIFF")
            array=t.pages[0].asarray()
            if array.shape!=(1080,1080) or array.dtype.kind!="u" or array.dtype.itemsize!=2:
                raise ValueError("Unexpected image geometry")
        pixel_count+=array.size
        over_255+=int(np.count_nonzero(array>255))
        pixel_hash=digest(struct.pack(">QQB",1080,1080,16)+array.astype("<u2").tobytes())
        pair=[digest(file),pixel_hash]
        input_pairs.append(pair)
        # No fitted normalization or 8-bit conversion.
        expected=(array.astype(np.float64)/65535 if scale=="full_range" else array).astype("<f4")
        restored=np.rint(expected.astype(np.float64)*65535) if scale=="full_range" else expected
        if not np.array_equal(restored,array):
            raise ValueError("Integer round-trip failed")
        key=tuple(row[k] for k in ("acquisition_id","plate_id","well_id","site_id"))
        sites.setdefault(key,{})[row["channel_id"]]=(pair,expected)
    assert len(rows)==16 and len(sites)==2 and total_bytes==42801530
    if stable(input_pairs)!=TIFF_FINGERPRINT:
        raise ValueError("Prior TIFF sample fingerprint differs")
    ordered=[]
    for key,channels in sorted(sites.items()):
        ordered_channels=[channels[str(i)] for i in range(1,9)]
        tensor=np.stack([v[1] for v in ordered_channels],axis=0)[None]
        assert tensor.shape==(1,8,1080,1080) and tensor.dtype==np.dtype("<f4")
        tensor_hash=digest(struct.pack(">QQQQ",1,8,1080,1080)+tensor.tobytes(order="C"))
        ordered.append([stable([v[0] for v in ordered_channels]),tensor_hash])
    fingerprint=stable(ordered)
    result=json.loads(report.read_text())
    assert result["source_sha256"]=={"metadata":MANIFEST_SHA,"contract":digest(contract.read_bytes()),
                                     "ordered_input_tensor_digests":fingerprint}
    for key,value in {"prepared_sites":2,"decoded_tiffs":16,"tensor_values":pixel_count,
                      "total_tensor_bytes":4*pixel_count,"total_file_bytes":total_bytes,
                      "expected_channel_count":8,"tensor_height":1080,"tensor_width":1080,
                      "cross_split_tensor_groups":0,"raw_count_channels":8 if scale=="raw_counts" else 0,
                      "full_range_channels":8 if scale=="full_range" else 0}.items():
        assert result["counts"][key]==value,key
    print(json.dumps({"reference_agrees":True,"tifffile":tifffile.__version__,"imagecodecs":imagecodecs.__version__,
                      "scale":scale,"tensor_values":pixel_count,"exact_integer_roundtrip":True,
                      "values_above_255":over_255,"ordered_input_tensor_digests":fingerprint},indent=2))


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    make=sub.add_parser("contract")
    make.add_argument("--scale",required=True,choices=("raw_counts","full_range"))
    make.add_argument("--output",required=True,type=Path)
    check=sub.add_parser("verify")
    check.add_argument("--sample",required=True,type=Path)
    check.add_argument("--contract",required=True,type=Path)
    check.add_argument("--report",required=True,type=Path)
    args=p.parse_args()
    if args.command=="contract":
        with args.output.open("x",encoding="utf-8") as f:
            f.write(json.dumps(contract_for(args.scale),indent=2)+"\n")
    else: verify(args.sample,args.contract,args.report)


if __name__=="__main__":
    main()
