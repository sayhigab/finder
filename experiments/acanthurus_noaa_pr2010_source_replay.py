"""Replay native public-domain NOAA page photos and bounded bank copy screen.

No model, specimen claim, training or independent test. NOAA's 2010 nominal
bahianus is retained as a historical label, not silently reassigned.
"""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, HOLD, MANIFEST, digest, pin, manifest_rows,
)
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_query_copy_guard as guard
from finder_audit import source_photo_rights_hold as rights

PDF_SHA = "34d123c7dfa8824e6763557fb5fe2e650d83362557e5ca656aa421bc4fc2620d"
# Frozen page and embedded object IDs from pdfimages -list, with separate
# two-reader native box nominations (not taxonomic labels).
ITEMS = (
    ("X", 138, 1143, "Acanthurus bahianus", (431,294), "9b5ff8694111359ed203f3d5c6ae5f68aad269e7e1579e3bb06db9fb7d18154e", (4,0,366,218), (0,0,365,218), "historical_label_and_overlap"),
    ("Y", 139, 1157, "Acanthurus chirurgus", (402,267), "888417b617263f74d3f6d43a62aacb8a57284ec0bfd8a4f650a2ba90968fc6ef", (33,61,355,213), (33,55,355,211), "isolated_development_candidate"),
    ("Z", 140, 1175, "Acanthurus coeruleus", (307,209), "5e83d3bee6bd5f420c25b3e7f3ac7ac0cd50f8e2757b50fd11a277fb8fca582f", (40,13,297,209), (40,13,295,209), "tail_edge_and_low_contrast"),
)


def iou(a,b):
    area=lambda x:(x[2]-x[0])*(x[3]-x[1])
    overlap=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    return overlap/(area(a)+area(b)-overlap)


def run(pdf, bank):
    import fitz
    if digest(pdf.read_bytes()) != PDF_SHA:
        raise ValueError("NOAA publication pin mismatch")
    with ExitStack() as stack:
        doc=stack.enter_context(fitz.open(pdf))
        if doc.page_count!=207:
            raise ValueError("NOAA page count mismatch")
        if "All photographs provided in this document were taken by NOAA" not in doc[4].get_text():
            raise ValueError("NOAA photo rights context mismatch")
        zs={}
        for name,sha in list(ARCHIVES.items())[:3]:
            path=bank/name
            if digest(path.read_bytes())!=sha:
                raise ValueError("Bank archive pin mismatch")
            zs[name]=stack.enter_context(ZipFile(path))
        meta=zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        rows=manifest_rows(meta,"registry16.json",REG)["rows"]
        held=rights.linked_digital_tokens(rows,rights.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,rows))
        loc={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        hashes=[];skipped=0
        for row in rows:
            if row["record_id"] in held or row["rights_state"]!="verified_declared":
                continue
            src=loc[row["file"]];raw=pin(zs[src["archive"]],src["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:
                raise ValueError("Bank asset size mismatch")
            try: im=v._image(raw)
            except h.NasoFieldError:
                skipped+=1
                continue
            hashes.append(guard.fingerprints(im))
        results=[]
        for token,p,x,label,dimensions,raw_pin,a,b,decision in ITEMS:
            page=doc[p-1]
            if label not in page.get_text():
                raise ValueError("NOAA nominal caption changed")
            rects=page.get_image_rects(x)
            if len(rects)!=1 or digest(doc.xref_stream_raw(x))!=raw_pin:
                raise ValueError("NOAA object placement mismatch")
            pix=fitz.Pixmap(doc,x)
            if (pix.width,pix.height)!=dimensions or pix.n!=4 or pix.alpha:
                raise ValueError("Unexpected native CMYK image")
            rgb=fitz.Pixmap(fitz.csRGB,pix)
            raw=rgb.tobytes("png");image=v._image(raw)
            rendered=page.get_pixmap(matrix=fitz.Matrix(150/72,150/72),clip=rects[0],colorspace=fitz.csRGB,alpha=False)
            scaled=Image.open(io.BytesIO(rendered.tobytes("png"))).resize(image.size,Image.Resampling.BILINEAR)
            aa,bb=np.asarray(image,dtype=np.float32),np.asarray(scaled,dtype=np.float32)
            interior_error=float(np.abs(aa[3:-3,3:-3]-bb[3:-3,3:-3]).mean())
            if interior_error>3:
                raise ValueError("Native extraction not consistent with rendered placement")
            f=guard.fingerprints(image)
            results.append({"token":token,"pdf_page":p,"xref":x,"source_nominal_label":label,
                            "native_dimensions":list(dimensions),"native_stream_sha256":raw_pin,"converted_rgb_sha256":digest(raw),
                            "render_interior_mean_absolute_difference":round(interior_error,3),
                            "two_reader_bbox_iou":round(iou(a,b),4),"development_disposition":decision,
                            "exact_registry_byte_matches":sum(row["sha256"] in (digest(raw),raw_pin) for row in rows),
                            "transformed_hash_candidates":sum(guard.hash_candidate(f,g) for g in hashes),
                            "model_eligible":False,"independence_certified":False})
        return {"schema":"finder-noaa-pr2010-documentary-photo-replay-v1","pdf_sha256":PDF_SHA,
                "registry_sha256":REG,"holds_sha256":HOLD,"registry_records":len(rows),
                "nonheld_supported_bank_assets_hash_compared":len(hashes),
                "held_assets_not_decoded":len(held),"unsupported_nonheld_assets_not_compared":skipped,
                "fitz_version":fitz.VersionBind,"photo_results":results,"gallery_promotion":False,
                "scientific_validation":False,"training_performed":False,"independence_certified":False}


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
