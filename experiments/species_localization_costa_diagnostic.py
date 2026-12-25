"""Post-hoc localization extrapolation diagnostic, not a validation or selection rule."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np

from finder_audit.species_engine import load_backbone, open_rgb
from finder_audit.species_localization import spatial_encoder, load_spatial
from species_localization_costa import PIN, PINS, load_selection, hash_image, json_write
from species_pilot_selection import digest


def run(a):
    rows=load_selection(a.selection)
    r=json.loads(a.review.read_text())
    s=json.loads(a.screen.read_text())
    hf=a.media/"hashes.json"
    h=json.loads(hf.read_text())
    if (r["selection_sha256"]!=PIN or s["selection_sha256"]!=PIN or h["selection_sha256"]!=PIN or
            r["hashes_sha256"]!=digest(hf) or s["review_sha256"]!=digest(a.review) or
            not r["completed_before_predictions"] or digest(a.localizer)!=PINS["localizer"]):
        raise ValueError("Unbound diagnostic")
    ex=set(s["cross_excluded"])|set(s["within_exact"])|set(s["within_dhash"])
    keep=[i for i,d in enumerate(r["photo_decisions"]) if d=="visible_annotated_animal_no_person" and i not in ex]
    cells=[];boxes=[];center_clip=size_clip=0
    head=load_spatial(a.localizer); encode=spatial_encoder(load_backbone(a.backbone))
    for i in keep:
        p=a.media/"photos"/f"{i+1:04d}.jpg"
        if hash_image(p)!=h["evidence"][i]["hashes"]:
            raise ValueError("Changed retained image")
        g=encode(open_rgb(p)); proposal=head.propose(g); cell=proposal["cell"]
        raw=head.box_coef@((g[cell]-head.box_mean)/head.box_scale)+head.box_intercept
        center_clip+=int(np.any(np.abs(raw[:2])>.5))
        size_clip+=int(np.any(raw[2:]>0)|np.any(raw[2:]<-16))
        cells.append(cell);boxes.append(tuple(proposal["box_xyxy_normalized"]))
    result={"status":"post_hoc_exploratory_no_selection_change","n":len(keep),
            "review_sha256":digest(a.review),"screen_sha256":digest(a.screen),
            "localizer_sha256":digest(a.localizer),"cell_counts":dict(Counter(str(c) for c in cells)),
            "distinct_exact_boxes":len(set(boxes)),"center_offset_clipped":center_clip,
            "size_log_clipped":size_clip,"automatic_identifications":0,
            "note":"Clipping is numerical bounding, not calibration. No ground truth boxes in this collection."}
    if a.output.exists():
        raise ValueError("Choose fresh diagnostic output")
    json_write(a.output,result);print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("selection","media","review","screen","localizer","backbone","output"):
        p.add_argument("--"+k,type=Path,required=True)
    run(p.parse_args())
