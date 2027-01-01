"""Negative transfer check of controlled silhouette masks on prior field boxes."""
from contextlib import ExitStack
from fractions import Fraction
import argparse
import io
import json
from pathlib import Path
from statistics import median
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps
from experiments.acanthurus_controlled_silhouette_replay import ARCHIVES,digest,component_mask,PRIMARY,WIDTH,USAGE
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as holds

PLAN = "8d28ee500bf11df11f1e4044f631756e3c7e23fe6d8d1ee8d31392ab43ddc711"
REG = "4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6"
HOLD = "31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839"
BOX = "2705d15eedf2fc406aa9756a7f2e7f854f28eadd2ef69efde0b8410297c3201d"


def outside_fraction(mask, box):
    h,w=mask.shape
    x0,y0,x1,y1=box
    x,X=x0*w//1000,(x1*w+999)//1000
    y,Y=y0*h//1000,(y1*h+999)//1000
    total=int(np.count_nonzero(mask))
    return None if total==0 else Fraction(total-int(np.count_nonzero(mask[y:Y,x:X])),total)


def summarize(vals):
    measured=[v for v in vals if v is not None]
    return {"empty_masks":len(vals)-len(measured),
            "masks_measured":len(measured),
            "outside_fraction_min":round(float(min(measured)),6) if measured else None,
            "outside_fraction_median":round(float(median(measured)),6) if measured else None,
            "outside_fraction_max":round(float(max(measured)),6) if measured else None,
            "outside_gt_5pct":sum(v>Fraction(5,100) for v in measured),
            "outside_gt_10pct":sum(v>Fraction(10,100) for v in measured)}


def run(folder):
    if digest((folder/"field-control-protocol.json").read_bytes()) != PLAN:
        raise ValueError("Frozen field containment plan mismatch")
    with ExitStack() as stack:
        archives={}
        for filename,pin in ARCHIVES.items():
            p=folder/filename
            if digest(p.read_bytes())!=pin:
                raise ValueError("Archive mismatch")
            archives[filename]=stack.enter_context(ZipFile(p))
        z=archives[next(iter(ARCHIVES))]
        def read(name,pin):
            raw=z.read(name)
            if digest(raw)!=pin:
                raise ValueError("Snapshot pin mismatch")
            return raw
        registry=json.loads(read("registry16.json",REG))
        rows=registry["rows"]
        hold=holds.read_holds(read("rights-hold-registry16.json",HOLD),REG,rows)
        linked=holds.linked_digital_tokens(rows,hold)
        eligible={r["record_id"]:r for r in rows if r["record_id"] not in linked
                  and r["modality"] in s.MODALITIES and r["taxon"]["rank"]=="species"
                  and r["taxon"]["name"] in s.LABELS
                  and registry["audit"][r["record_id"]]["state"] in s.STATES}
        boxes=s.boxes_manifest(read("boxes-rights-hold-registry16.json",BOX),REG,eligible)
        holds.require_all_linked_gallery_held(rows,hold,set(boxes))
        if len(rows)!=85 or len(linked)!=1 or len(boxes)!=14:
            raise ValueError("Frozen gallery population changed")
        entries={x["file"]:x for x in json.loads(z.read("restore-snapshot.json"))["originals"]}
        results={"white":[],"border_median":[]}
        for token in sorted(boxes):
            r=eligible[token]
            spec=entries[r["file"]]
            raw=archives[spec["archive"]].read(spec["entry"])
            if digest(raw)!=r["sha256"] or len(raw)!=r["bytes"]:
                raise ValueError("Original mismatch")
            with Image.open(io.BytesIO(raw)) as photo:
                im=ImageOps.exif_transpose(photo).convert("RGB")
            w,h=im.size
            if w>WIDTH:
                im=im.resize((WIDTH,round(h*WIDTH/w)),Image.Resampling.LANCZOS)
            for route in results:
                mask=component_mask(im,route,PRIMARY)
                results[route].append(None if mask is None else outside_fraction(mask,boxes[token]))
    return {"schema":"finder-field-silhouette-containment-dev-v1","usage":USAGE,
            "status":"abstain","identified_taxon":None,"supported_taxonomic_rank":None,
            "confidence":None,"model_eligible":False,"inference_eligible":False,
            "scientific_validation":False,"training_performed":False,
            "independence_certified":False,"mask_ground_truth_available":False,
            "gallery_assets":len(boxes),"held_pixels_decoded":0,
            "field_shape_descriptors_emitted":0,"primary_threshold":PRIMARY,
            "protocol_sha256":PLAN,"registry_sha256":REG,"boxes_sha256":BOX,"holds_sha256":HOLD,
            "routes":{k:summarize(v) for k,v in results.items()}}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-folder",required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.private_folder),sort_keys=True,indent=2))


if __name__=="__main__":
    main()
