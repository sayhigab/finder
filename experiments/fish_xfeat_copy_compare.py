"""Compare official fixed XFeat to existing hash/SIFT digital candidate screen."""
from collections import Counter
from contextlib import ExitStack
from itertools import combinations
import json
from pathlib import Path
import socket
import sys
import tempfile
import time
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps
if __package__:
    from . import acanthurus_historical_satellite_compare as wave
    from . import fish_geometry_copy_compare as old
else:
    import acanthurus_historical_satellite_compare as wave
    import fish_geometry_copy_compare as old
from finder_audit import geometric_duplicates as g
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_rights_hold as rights
from finder_audit import fish_dev_retrieval as d

REVISION = "e92685f57f8318b18725c5c8c0bd28c7fe188d9a"
UPSTREAM_PINS = {
    "weights/xfeat.pt":"0f5187fd7bedd26c7fe6acc9685444493a165a35ecc087b33c2db3627f3ea10b",
    "LICENSE":"c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    "modules/__init__.py":"e19469abdce05280ae3adb40cdea9cfe7d50dcb8a3619cc98382a4a46236c386",
    "modules/xfeat.py":"385ccd31d095b0d4176b04e982088b85321b11ade4324f83b097ee6524f2a6e7",
    "modules/model.py":"d9a665f18fcea5eaf3e278925e1a92103afcba9051e05b2334f3daa29f411964",
    "modules/interpolator.py":"d63a6163eb6fff81e8720231f62537a42a69fccb44dc8851b04de5115daab4da"}
METHODS = ("hash_original","hash_transform","sift","sift_with_mirror",
           "xfeat","xfeat_with_mirror","hash_sift_union","hash_xfeat_union","all_union")


def xfeat_view(im, model, torch):
    gray = im.convert("L")
    gray.thumbnail((g.LONG_EDGE,g.LONG_EDGE),Image.Resampling.LANCZOS)
    size = gray.size
    if min(size) < 32:
        return g.Features(np.empty((0,2),dtype=np.float32),None,size)
    tensor = torch.from_numpy(np.array(gray,dtype=np.float32)/255)[None,None]
    result = model.detectAndCompute(tensor,top_k=g.KEYPOINT_LIMIT)[0]
    points = np.ascontiguousarray(result["keypoints"].cpu().numpy(),dtype=np.float32)
    desc = np.ascontiguousarray(result["descriptors"].cpu().numpy(),dtype=np.float32)
    if (points.shape != (len(desc),2) or desc.ndim != 2 or desc.shape[1]!=64
            or len(desc)>g.KEYPOINT_LIMIT or not np.isfinite(points).all()
            or not np.isfinite(desc).all()):
        raise ValueError("Invalid XFeat descriptor shape or values")
    if len(desc)<2:
        return g.Features(np.empty((0,2),dtype=np.float32),None,size)
    return g.Features(points,desc,size)


def geometry_pair(a,b,cv2,matcher):
    direct = g.match_features(a[0],b[0],cv2,matcher) is not None
    mirrored = direct or g.match_features(a[0],b[1],cv2,matcher) is not None or g.match_features(a[1],b[0],cv2,matcher) is not None
    return direct,mirrored


def union_out(hits, x):
    hx, sm, xm = hits["hash_transform"],hits["sift_with_mirror"],x[1]
    return {**hits,"xfeat":x[0],"xfeat_with_mirror":xm,
            "hash_sift_union":hx or sm,"hash_xfeat_union":hx or xm,"all_union":hx or sm or xm}


def compare(a,b,cv2,matcher):
    prev = old.compare(a[0],b[0],cv2,matcher)
    x = geometry_pair(a[1],b[1],cv2,matcher)
    return union_out(prev,x)


def read_original(zs,locations,row):
    loc=locations[row["file"]]
    if loc["sha256"]!=row["sha256"] or loc["bytes"]!=row["bytes"]:
        raise ValueError("Archive locator identity mismatch")
    raw=wave.pin(zs[loc["archive"]],loc["entry"],row["sha256"])
    if len(raw)!=row["bytes"]:
        raise ValueError("Archive original size mismatch")
    return v._image(raw)


def run(folder, upstream):
    # Verify only the original upstream modules needed for this offline run.
    for filename,pin in UPSTREAM_PINS.items():
        if wave.digest((upstream/filename).read_bytes())!=pin:
            raise ValueError("Official XFeat source/weights pin mismatch")
    import torch
    import cv2
    import PIL
    import importlib.metadata
    if torch.cuda.is_available():
        raise ValueError("CPU-only experiment requires CPU runtime")
    d.configure_cpu_threads(torch);cv2.setNumThreads(1)
    if "modules" in sys.modules:
        raise ValueError("Unexpected already-loaded upstream module")
    sys.path.insert(0,str(upstream.resolve()))
    with patch.object(socket.socket,"connect",d._network_blocked),patch.object(socket.socket,"connect_ex",d._network_blocked),patch.object(socket,"create_connection",d._network_blocked):
        from modules.xfeat import XFeat
        # Use explicit safe tensor loading, no hub execution or remote lookup.
        weights=torch.load(upstream/"weights/xfeat.pt",map_location="cpu",weights_only=True)
        model=XFeat(weights=weights,top_k=g.KEYPOINT_LIMIT).eval()
        detector=cv2.SIFT_create(nfeatures=g.KEYPOINT_LIMIT);matcher=cv2.BFMatcher(cv2.NORM_L2)
        with ExitStack() as stack:
            zs={}
            for name,sha in list(wave.ARCHIVES.items())[:3]:
                p=folder/name
                if wave.digest(p.read_bytes())!=sha:
                    raise ValueError("Archive pin mismatch")
                zs[name]=stack.enter_context(ZipFile(p))
            meta=zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
            bank=wave.manifest_rows(meta,"registry16.json",wave.REG)
            rows=bank["rows"]
            hold=rights.read_holds(wave.pin(meta,"rights-hold-registry16.json",wave.HOLD),wave.REG,rows)
            permitted,linked=old.allowed_rows(rows,hold)
            locations={x["file"]:x for x in json.loads(wave.pin(meta,"restore-snapshot.json",wave.MANIFEST))["originals"]}
            if len(rows)!=85 or len(hold)!=1 or len(locations)!=85:
                raise ValueError("Frozen cohort changed")
            phases=Counter()
            def describe(im,work):
                start=time.monotonic();baseline=old.descriptors(im,work,cv2,detector)
                phases["hash_sift_extraction"]+=time.monotonic()-start
                start=time.monotonic()
                x=(xfeat_view(im,model,torch),xfeat_view(ImageOps.mirror(im),model,torch))
                phases["xfeat_extraction"]+=time.monotonic()-start
                return baseline,x
            usable=[];excluded=0
            with tempfile.TemporaryDirectory(prefix="finder-copy-control-") as tmp:
                work=Path(tmp)
                for row in permitted:
                    try:
                        im=read_original(zs,locations,row)
                    except h.NasoFieldError:
                        excluded+=1;continue
                    if im.width*im.height>g.MAX_PIXELS:
                        excluded+=1;continue
                    usable.append((row,describe(im,work)))
                if len(usable)!=82:
                    raise ValueError("Earlier decode cohort changed")
                copies={}
                seen=set();selected=[]
                for row,desc in usable:
                    if row["sha256"] not in seen:
                        seen.add(row["sha256"]);selected.append((row,desc))
                    if len(selected)==old.COPY_N:break
                candidate_pairs=Counter();start=time.monotonic()
                for (_,a),(_,b) in combinations(usable,2):
                    result=compare(a,b,cv2,matcher)
                    candidate_pairs.update(k for k,s in result.items() if s)
                phases["all_original_pair_comparisons"]=time.monotonic()-start
                for name in old.TRANSFORMS:
                    total=Counter()
                    for row,desc in selected:
                        im=read_original(zs,locations,row)
                        copy=old.artificial_copy(im,name)
                        other=describe(copy,work)
                        result=compare(desc,other,cv2,matcher)
                        total.update(k for k,s in result.items() if s)
                    copies[name]={k:total[k] for k in METHODS}
            return {"schema":"finder-xfeat-copy-dev-v1","usage":r.USAGE,"registry_rows":len(rows),
                 "hold_rows_excluded":linked,"decoded_originals":len(usable),"decode_or_size_excluded":excluded,
                 "xfeat_featureless_originals":sum(desc[1][0].descriptors is None for _,desc in usable),
                 "original_pairs":len(usable)*(len(usable)-1)//2,"same_source_origins":len(selected),
                 "original_candidate_pairs":{k:candidate_pairs[k] for k in METHODS},
                 "synthetic_same_source_hits":copies,"synthetic_total_hits":{k:sum(x[k] for x in copies.values()) for k in METHODS},
                 "upstream_revision":REVISION,"upstream_weights_sha256":UPSTREAM_PINS["weights/xfeat.pt"],
                 "runtime":{"torch":torch.__version__,"opencv":cv2.__version__,"numpy":np.__version__,"pillow":PIL.__version__,
                            "tqdm":importlib.metadata.version("tqdm")},
                 "seconds":{k:round(x,3) for k,x in phases.items()},"top_keypoints":g.KEYPOINT_LIMIT,
                 "max_long_edge":g.LONG_EDGE,"same_geometry_rule":g.ALGORITHM,"new_duplicates_confirmed":False,
                 "independence_certified":False,"scientific_validation":False,"training_performed":False,
                 "model_eligible":False,"species_accuracy":None,"confidence":None}


if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("Usage: script private_archive_folder reviewed_upstream_checkout")
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
