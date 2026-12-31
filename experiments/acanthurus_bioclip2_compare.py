"""Frozen BioCLIP 2 comparison on rights-cleared development references only."""
import argparse
from collections import Counter, defaultdict
from contextlib import contextmanager
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import socket
import statistics
import stat
import sys
import time
from unittest.mock import patch

import numpy as np

from experiments import source_photo_color_stress as gate
from experiments.acanthurus_biocap_compare import CACHE_RUNTIME
from finder_audit import fish_dev_retrieval as d
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_bioclip as b
from finder_audit import source_photo_gallery_cache as g
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s

MODEL = "imageomics/bioclip-2"
REVISION = "2957b322090f9cb17ae72c71981c7218a28d81e0"
CONFIG = "1bf947e96e943fe50efd5c3e26c37f843a2fa3c358967719a68c8a6d17ce68c8"
WEIGHTS = "b7b2bf6fbc95799e42630e394cf95803892ab447c1a8ab629dbc82fbeaf7dfef"
WEIGHTS_BYTES = 1_710_517_724
FEATURES = 768
METHOD = "bioclip2_frozen"
METHODS = (*g.MODELS,METHOD)
VIEWS = ("whole","crop")


@contextmanager
def verified_weight_file(fd):
    """Pin the exact open file; use the same descriptor for the safe mmap."""
    rawfd=os.open("open_clip_model.safetensors",os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd)
    with os.fdopen(rawfd,"rb") as stream:
        st=os.fstat(stream.fileno())
        v._private_mode(st,"BioCLIP 2 weights")
        if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size!=WEIGHTS_BYTES:
            r.fail("Invalid BioCLIP 2 weight file")
        identity=lambda f:(f.st_dev,f.st_ino,f.st_size,f.st_mtime_ns,f.st_ctime_ns,f.st_nlink)
        if hashlib.file_digest(stream,"sha256").hexdigest()!=WEIGHTS or identity(st)!=identity(os.fstat(stream.fileno())):
            r.fail("BioCLIP 2 weight pin mismatch")
        # Linux fd path is the already-validated file, not a second lookup of
        # the supplied filename. No fallback path if unavailable.
        yield f"/proc/self/fd/{stream.fileno()}"
        if identity(st)!=identity(os.fstat(stream.fileno())):
            r.fail("BioCLIP 2 weight file changed while loading")


def load_model(fd):
    config=v._private_read(fd,"open_clip_config.json",h.MAX_CONFIG,"BioCLIP 2 config")
    v._pin(config,CONFIG,"BioCLIP 2 config")
    cfg=h._json(config,"BioCLIP 2 config")
    with verified_weight_file(fd) as path:
        torch,open_clip=b.runtime()
        from safetensors import safe_open
        if importlib.metadata.version("safetensors")!="0.5.3":
            r.fail("Unexpected safe tensor runtime")
        # The same pinned open file is mapped; no pickle, remote code or
        # duplicate full weight-byte allocation. Model load copies strictly.
        with safe_open(path,framework="pt",device="cpu") as reader:
            state={key:reader.get_tensor(key) for key in reader.keys()}
            tensor_count=len(state)
            parameters=sum(x.numel() for x in state.values())
            if tensor_count!=446 or parameters!=427616513 or any(type(k) is not str or type(x) is not torch.Tensor
                    or x.device.type!="cpu" or x.dtype!=torch.float32
                    or not bool(torch.isfinite(x).all()) for k,x in state.items()):
                r.fail("BioCLIP 2 expected finite FP32 CPU tensor dictionary")
            model=open_clip.CLIP(**cfg["model_cfg"]).cpu().float()
            model.load_state_dict(state,strict=True)
            del state
    model.eval().requires_grad_(False)
    transform=open_clip.image_transform(cfg["model_cfg"]["vision_cfg"]["image_size"],is_train=False,
        mean=tuple(cfg["preprocess_cfg"]["mean"]),std=tuple(cfg["preprocess_cfg"]["std"]),
        resize_mode="shortest",interpolation="bicubic")
    return torch,model,transform,tensor_count,parameters


def descriptor(torch,model,transform,image):
    with torch.inference_mode():
        x=transform(image).unsqueeze(0).to(device="cpu",dtype=torch.float32)
        z=model.encode_image(x,normalize=True).detach().cpu().numpy()
    if (z.shape!=(1,FEATURES) or z.dtype!=np.float32 or not np.isfinite(z).all()
            or abs(float(np.linalg.norm(z.astype(np.float64)))-1.)>1e-4):
        r.fail("Invalid normalized BioCLIP 2 descriptor")
    return z[0].copy()


def compare(rows,features,supported,methods=METHODS):
    result={}
    for view in VIEWS:
        result[view]={}
        for method in methods:
            by_label=Counter()
            nearest=Counter()
            centroid=Counter()
            b_to_t_nearest=b_to_t_centroid=0
            for i,allowed in supported:
                label=rows[i]["taxon"]["name"]
                query=features[i][view][method]
                scores={j:float(np.dot(query,features[j][view][method])) for j in allowed}
                if any(not np.isfinite(value) for value in scores.values()):
                    r.fail("Invalid nearest score")
                j=min(allowed,key=lambda j:(-scores[j],rows[j]["sha256"]))
                nearest_label=rows[j]["taxon"]["name"]
                groups=defaultdict(list)
                for j in allowed:
                    groups[rows[j]["taxon"]["name"]].append(features[j][view][method])
                cent={}
                for name,vectors in groups.items():
                    mean=np.mean(vectors,axis=0,dtype=np.float64)
                    norm=np.linalg.norm(mean)
                    if not np.isfinite(norm) or norm<=0:
                        r.fail("Invalid centroid")
                    cent[name]=float(np.dot(query,mean/norm))
                best=min(cent,key=lambda name:(-cent[name],name))
                by_label[label]+=1
                nearest[label]+=nearest_label==label
                centroid[label]+=best==label
                b_to_t_nearest+=label=="Acanthurus bahianus" and nearest_label=="Acanthurus tractus"
                b_to_t_centroid+=label=="Acanthurus bahianus" and best=="Acanthurus tractus"
            result[view][method]={"queries":len(supported),"nearest_nominal_hits":sum(nearest.values()),
                "centroid_nominal_hits":sum(centroid.values()),"by_source_label":{
                    k:{"queries":by_label[k],"nearest_hits":nearest[k],"centroid_hits":centroid[k]} for k in sorted(by_label)},
                "bahianus_to_tractus_nearest":b_to_t_nearest,"bahianus_to_tractus_centroid":b_to_t_centroid}
    return result


def run(a):
    ancillary=[a.registry,a.boxes,a.holds,a.cache]
    if a.usage!=r.USAGE or len(set(ancillary))!=len(ancillary):
        r.fail("Distinct pinned inputs and explicit development usage required")
    with v._root_fd(a.private_root) as fd, v._root_fd(a.model_root) as mfd:
        rows,boxes,supported,excluded,_,_=gate.gallery(fd,a.registry,a.registry_sha256,a.boxes,a.boxes_sha256,a.holds,a.holds_sha256,ancillary)
        g.verify_crops(fd,rows,boxes)
        cache=g.parse_cache(v._private_read(fd,a.cache,g.MAX_CACHE,"baseline cache"),a.cache_sha256,
                            a.registry_sha256,a.boxes_sha256,CACHE_RUNTIME,rows,boxes)
        features=[{view:{method:cache[row["record_id"]][method][view] for method in g.MODELS}
                    for view in VIEWS} for row in rows]
        seconds=[]
        with patch.object(socket.socket,"connect",d._network_blocked),patch.object(socket.socket,"connect_ex",d._network_blocked),patch.object(socket,"create_connection",d._network_blocked):
            t=time.perf_counter()
            torch,model,transform,tensor_count,parameters=load_model(mfd)
            load_seconds=time.perf_counter()-t
            def encode(im):
                start=time.perf_counter()
                result=descriptor(torch,model,transform,im)
                seconds.append(time.perf_counter()-start)
                return result
            b.extract(fd,rows,boxes,features,METHOD,encode)
        result=compare(rows,features,supported)
    return {"schema":"finder-acanthurus-bioclip2-dev-v1","usage":a.usage,
            "registry_sha256":a.registry_sha256,"boxes_sha256":a.boxes_sha256,"holds_sha256":a.holds_sha256,
            "cache_sha256":a.cache_sha256,"baseline_cache_reused":True,
            "model":MODEL,"revision":REVISION,"weights_sha256":WEIGHTS,"weights_bytes":WEIGHTS_BYTES,
            "config_sha256":CONFIG,"state_tensor_count":tensor_count,"state_elements":parameters,
            "feature_dimension":FEATURES,"device":"cpu","threads":torch.get_num_threads(),
            "runtime":{k:importlib.metadata.version(k) for k in ("torch","torchvision","open_clip_torch","safetensors")},
            "gallery_count":len(rows),"held_digital_records_excluded":excluded,
            "supported_queries":len(supported),"allowed_pairs":sum(len(j) for _,j in supported),
            "comparison_rule":s.COMPARISON_RULE,"results":result,
            "load_seconds_including_hash":load_seconds,"views_processed":len(seconds),
            "median_view_seconds":statistics.median(seconds),"total_view_seconds":sum(seconds),
            "peak_rss_kib_linux_process":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "status":"abstain","identification":None,"confidence":None,
            "pretraining_overlap":"unknown_not_certified","previously_viewed":True,
            "training_performed":False,"scientific_validation":False,"model_eligible":False,"independence_certified":False}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("private-root","model-root"):
        p.add_argument("--"+name,type=Path,required=True)
    for name in ("registry","registry-sha256","boxes","boxes-sha256","holds","holds-sha256","cache","cache-sha256"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    a=p.parse_args(argv)
    try:
        output=run(a)
    except (ValueError,OSError,TypeError,RuntimeError,ImportError,h.NasoFieldError,KeyError,ArithmeticError,MemoryError):
        print("BioCLIP 2 development comparison blocked: invalid pinned inputs or CPU runtime.",file=sys.stderr)
        return 2
    print(json.dumps(output,indent=2,sort_keys=True,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
