"""Compare fixed copy screens against gallery and unlinked real documentary assets."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image, ImageOps, __version__ as pillow_version
import numpy as np
from finder_audit import source_photo_query_copy_guard as guard
from finder_audit import source_photo_rights_hold as rights
from finder_audit import naso_field_views as v
from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, HOLD, MANIFEST, BOX, digest, pin, manifest_rows,
)
from experiments.acanthurus_noaa_flickr_replay import DISPLAY

PLAN = "54f3845e5c46f6ec4f9ffa2f60d424cabb0844ae3abf0472eedaa4091fa64e46"

def variants(im, focal):
    w,h=im.size
    yield "jpeg65",im,"JPEG",65
    yield "resize75",im.resize((w*3//4,h*3//4),Image.Resampling.LANCZOS),"JPEG",90
    yield "mirror",ImageOps.mirror(im),"PNG",None
    yield "rotate90",im.transpose(Image.Transpose.ROTATE_90),"PNG",None
    yield "center80",im.crop((w//10,h//10,9*w//10,9*h//10)),"PNG",None
    yield "center40",im.crop((3*w//10,3*h//10,7*w//10,7*h//10)),"PNG",None
    if focal:
        yield "native_focal",im.crop((523,145,771,428)),"PNG",None

def encode(im,kind,quality):
    out=io.BytesIO()
    im.save(out,format=kind,**({} if quality is None else {"quality":quality}))
    return out.getvalue()

def run(source,bank):
    if digest((source/"context-copy-plan.txt").read_bytes())!=PLAN:
        raise ValueError("Predeclared transform plan mismatch")
    with ExitStack() as stack:
        zs={}
        for name,sha in list(ARCHIVES.items())[:3]:
            path=bank/name
            if digest(path.read_bytes())!=sha:
                raise ValueError("Bank archive pin mismatch")
            zs[name]=stack.enter_context(ZipFile(path))
        meta=zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        reg=manifest_rows(meta,"registry16.json",REG)
        held=rights.linked_digital_tokens(reg["rows"],rights.read_holds(
            pin(meta,"rights-hold-registry16.json",HOLD),REG,reg["rows"]))
        boxes=json.loads(pin(meta,"boxes-rights-hold-registry16.json",BOX))
        selected={r["record_id"] for r in boxes["rows"]}
        loc={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        gallery=[]
        for row in reg["rows"]:
            if row["record_id"] not in selected:
                continue
            if row["record_id"] in held or row["rights_state"]!="verified_declared":
                raise ValueError("Gallery rights scope changed")
            item=loc[row["file"]]
            raw=pin(zs[item["archive"]],item["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:
                raise ValueError("Gallery bytes mismatch")
            gallery.append(v._image(raw))
        if len(gallery)!=14:
            raise ValueError("Reference count changed")
        context=[]
        for name,sha,size,_ in DISPLAY:
            raw=(source/name).read_bytes()
            if digest(raw)!=sha:
                raise ValueError("Display pin mismatch")
            im=v._image(raw)
            if im.size!=size:
                raise ValueError("Display size mismatch")
            context.append(im)
        cv2=guard.g._opencv()
        old=cv2.getNumThreads();cv2.setNumThreads(1)
        try:
            detector=cv2.SIFT_create(nfeatures=guard.g.KEYPOINT_LIMIT)
            matcher=cv2.BFMatcher(cv2.NORM_L2)
            def features(im):
                return guard.fingerprints(im),guard.geometry_features(im,cv2,detector)
            def compare(a,b):
                hashed=guard.hash_candidate(a[0],b[0])
                a,b=a[1],b[1]
                pairs=((a[0],b[0]),(a[0],b[1]),(a[1],b[0]))
                empty=all(x.descriptors is None or y.descriptors is None for x,y in pairs)
                geometric=any(guard.g.match_features(x,y,cv2,matcher) is not None for x,y in pairs)
                return {"hash":hashed,"geometry":geometric,"union":hashed or geometric,"featureless":empty}
            def totals(pairs):
                return {k:sum(x[k] for x in pairs) for k in ("hash","geometry","union","featureless")}
            gc=[features(x) for x in gallery]
            cc=[features(x) for x in context]
            rows=[]
            for i,im in enumerate(context):
                for transform,img,kind,quality in variants(im,focal=i==1):
                    raw=encode(img,kind,quality)
                    q=features(v._image(raw))
                    ctx=[compare(q,c) for c in cc]
                    gal=[compare(q,g) for g in gc]
                    rows.append({"context_ordinal":i+1,"transformation":transform,
                                 "variant_sha256":digest(raw),"dimensions":list(img.size),
                                 "exact_context_bytes":any(digest(raw)==x[1] for x in DISPLAY),
                                 "own_context":ctx[i],"other_context":ctx[1-i],"gallery":totals(gal)})
            negative=totals([compare(g,c) for g in gc for c in cc])
        finally:
            cv2.setNumThreads(old)
    return {"schema":"finder-noaa-unlinked-context-copy-replay-v1","plan_sha256":PLAN,
            "bank16_registry_sha256":REG,"gallery_boxes_sha256":BOX,"rights_hold_sha256":HOLD,
            "runtime":{"opencv":cv2.__version__,"numpy":np.__version__,"pillow":pillow_version},
            "gallery_references":len(gc),"context_references":len(cc),"held_not_decoded":len(held),
            "variants":rows,"negative_gallery_to_context_pairs":len(gc)*len(cc),
            "negative_pair_candidates":negative,
            "gallery_only_variants_flagged":sum(bool(x["gallery"]["union"]) for x in rows),
            "context_own_variants_hash_flagged":sum(x["own_context"]["hash"] for x in rows),
            "context_own_variants_geometry_flagged":sum(x["own_context"]["geometry"] for x in rows),
            "context_own_variants_union_flagged":sum(x["own_context"]["union"] for x in rows),
            "scientific_validation":False,"independence_certified":False,"training_performed":False,
            "confirmed_duplicates":False,"model_eligible":False}

if __name__=="__main__":
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2))
