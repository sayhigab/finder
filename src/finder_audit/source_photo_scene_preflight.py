"""Audit multi-fish scene crop nominations without promoting crops to training data."""
import argparse
import io
import json
from pathlib import Path
import sys

from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import source_photo_upload as u

SCHEMA = "finder-source-photo-multifocal-preflight-v1"
MAX_CANDIDATES = 32


def _box(box, width, height):
    if (not isinstance(box, list) or len(box) != 4 or any(type(x) is not int for x in box)
            or not (0 <= box[0] < box[2] <= width and 0 <= box[1] < box[3] <= height)):
        r.fail("Invalid half-open native scene box")
    return box


def _matches(a, b):
    inter = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    return 100*inter >= 70*(s.area(a)+s.area(b)-inter)


def compare(raw, reviews):
    """Geometric agreement is nomination evidence, never focal identity."""
    im = v._image(raw)
    width, height = im.size
    if not isinstance(reviews, list) or len(reviews) != 2:
        r.fail("Exactly two scene reviews required")
    names = set()
    for read in reviews:
        r.keys(read, ("reviewer", "scene_focal", "candidates"))
        name = read["reviewer"]
        candidates = read["candidates"]
        if (not r.text(name, 120) or s.norm(name) in names
                or read["scene_focal"] not in ("context_only", "unknown")
                or not isinstance(candidates, list) or len(candidates) > MAX_CANDIDATES):
            r.fail("Distinct multi-focal reviews required")
        names.add(s.norm(name))
        seen = set()
        for candidate in candidates:
            r.keys(candidate, ("box", "pose", "isolation", "complete"))
            box = tuple(_box(candidate["box"], width, height))
            if (box in seen or candidate["pose"] not in u.POSE
                    or candidate["isolation"] not in ("isolated", "contaminated", "uncertain")
                    or type(candidate["complete"]) is not bool):
                r.fail("Invalid or duplicate scene nomination")
            seen.add(box)
    left, right = (read["candidates"] for read in reviews)
    links = [(i,j) for i,a in enumerate(left) for j,b in enumerate(right) if _matches(a["box"], b["box"])]
    pairs = [(i,j) for i,j in links if sum(k==i for k,_ in links)==1 and sum(k==j for _,k in links)==1]
    out = {"reader_nomination_counts": [len(left),len(right)], "iou70_links": len(links),
           "mutually_unique_links": len(pairs), "ambiguous_links": len(links)-len(pairs),
           "agreed_complete_pose": 0, "agreed_isolated": 0, "uncertain_or_contaminated": 0,
           "source_area_below_5pct": 0, "native_pixel_floor_pass": 0,
           "counterfactual_original_box_pass": 0, "counterfactual_crop_only_pass": 0,
           "crop_only_geometry_disagreement": 0, "admitted_candidates": 0}
    for i,j in pairs:
        a,b = left[i], right[j]
        x,y = a["box"], b["box"]
        box = (min(x[0],y[0]),min(x[1],y[1]),max(x[2],y[2]),max(x[3],y[3]))
        out["agreed_complete_pose"] += all(c["complete"] and c["pose"] in ("lateral","oblique") for c in (a,b))
        isolated = all(c["isolation"]=="isolated" for c in (a,b))
        out["agreed_isolated"] += isolated
        out["uncertain_or_contaminated"] += not isolated
        out["source_area_below_5pct"] += 20*s.area(box) < width*height
        native = im.crop(box)
        out["native_pixel_floor_pass"] += native.width>=160 and native.height>=90
        # Deliberately favorable declarations: measure a coordinate-reset
        # loophole, not the real presence, pose, isolation, or label.
        norm = [1000*box[0]//width,1000*box[1]//height,
                (1000*box[2]+width-1)//width,(1000*box[3]+height-1)//height]
        original_pass = u.assess(raw,"unambiguous","lateral","absent",norm)=="declared_focal_geometry_pass"
        buf = io.BytesIO(); native.save(buf,format="PNG")
        crop_pass = u.assess(buf.getvalue(),"unambiguous","lateral","absent",[0,0,1000,1000])=="declared_focal_geometry_pass"
        out["counterfactual_original_box_pass"] += original_pass
        out["counterfactual_crop_only_pass"] += crop_pass
        out["crop_only_geometry_disagreement"] += crop_pass and not original_pass
    return {"schema": SCHEMA, "usage": r.USAGE, "status": "scene_context_only",
            "source_width": width, "source_height": height,
            "whole_scene_intake":u.assess(raw,"context_only","unknown","unknown",None),
            "nomination_review_authenticated":False, "focal_identity_verified":False,
            "scientific_validation":False, "model_eligible":False, "training_performed":False,
            "independence_certified":False, "identified_taxon":None, "confidence":None, **out}


def run(root, manifest, pin, usage):
    if usage != r.USAGE:
        r.fail("Explicit development usage required")
    with v._root_fd(root) as fd:
        data = v._private_read(fd,manifest,512*1024,"scene manifest")
        v._pin(data,pin,"scene manifest")
        obj=h._json(data,"scene manifest")
        r.keys(obj,("schema","usage","source_file","source_sha256","source_bytes","reviews"))
        if (obj["schema"]!=SCHEMA or obj["usage"]!=r.USAGE or not h._sha(obj["source_sha256"])
                or type(obj["source_bytes"]) is not int or not 0<obj["source_bytes"]<=h.MAX_IMAGE_BYTES
                or v._name(obj["source_file"])==manifest):
            r.fail("Invalid source scene manifest")
        raw=v._private_read(fd,obj["source_file"],h.MAX_IMAGE_BYTES,"scene source")
        v._pin(raw,obj["source_sha256"],"scene source")
        if len(raw)!=obj["source_bytes"]:
            r.fail("Scene source bytes mismatch")
        return {"manifest_sha256":pin,**compare(raw,obj["reviews"])}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--manifest",required=True)
    p.add_argument("--manifest-sha256",required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    a=p.parse_args(argv)
    try:
        out=run(a.private_root,a.manifest,a.manifest_sha256,a.usage)
    except (h.NasoFieldError,ValueError,TypeError,OSError,ArithmeticError,RuntimeError,Warning):
        print("Scene preflight blocked: invalid source, review or pin.",file=sys.stderr)
        return 2
    print(json.dumps(out,sort_keys=True,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
