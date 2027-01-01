"""Two coauthor documentary images from the frozen Pinheiro 2015 supplement."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows,
)
from experiments.acanthurus_noaa_flickr_replay import DISPLAY, PR_RGB, load
from experiments.acanthurus_noaa_pr2010_source_replay import iou
from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_query_copy_guard as guard, source_photo_rights_hold as rights

PDF = "31ba6266731f6bfefa48f4aa7ccef1776903cb5a7c47d22817a3038a69729a51"
PLAN = "b33ba2c7f47ed77929f666507097e758068b372004a6683629bc7785837200e8"
ITEMS = (
    ("T", 596, 90, "Acanthurus bahianus", (472,287),
     "277831f48e2a08662b234ba0224a86767e52676de0f722f4c372f010e7e302c7",
     "ee5ec293cd4fcbd24a51cd3119e2e853da1dc031e8ad2aba756bd3ab6e314fd0"),
    ("U", 598, 91, "Acanthurus coeruleus", (472,308),
     "9eb2b0ea61e3d1e109a8989b491e660b97cd6ade49f2bad1bdc00cd23632a1a6",
     "58e6db80636361910be138cfe450fbcd39f621936d0a3b1f190381ece7749108"),
)


def read_pin(path, sha):
    data = path.read_bytes()
    if digest(data) != sha:
        raise ValueError("Source or review pin mismatch")
    return data


def run(source, bank, pr, flickr, review_pin):
    import fitz
    read_pin(source/"plan.txt", PLAN)
    reviews = json.loads(read_pin(source/"review.json", review_pin))["readers"]
    if len(reviews) != 2 or {r["id"] for r in reviews} != {"A", "B"}:
        raise ValueError("Two reader reports required")
    with ExitStack() as s:
        doc = s.enter_context(fitz.open(stream=read_pin(source/"S1.pdf", PDF), filetype="pdf"))
        if doc.page_count != 38:
            raise ValueError("Page roster differs")
        page = doc[31]
        text = page.get_text()
        archives = {}
        for name, sha in list(ARCHIVES.items())[:3]:
            path = bank/name
            if digest(path.read_bytes()) != sha:
                raise ValueError("Prior archive differs")
            archives[name] = s.enter_context(ZipFile(path))
        meta = archives["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        rows = manifest_rows(meta, "registry16.json", REG)["rows"]
        gallery = json.loads(pin(meta,"boxes-rights-hold-registry16.json",BOX))["rows"]
        gallery_ids = {r["record_id"] for r in gallery}
        held = rights.linked_digital_tokens(rows, rights.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,rows))
        loc = {i["file"]:i for i in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        bank_hashes, skipped = [], 0
        for row in rows:
            if row["record_id"] in held or row["rights_state"] != "verified_declared":
                continue
            item = loc[row["file"]]
            raw = pin(archives[item["archive"]],item["entry"],row["sha256"])
            if len(raw) != row["bytes"]:
                raise ValueError("Prior asset length mismatch")
            try:
                im = v._image(raw)
            except h.NasoFieldError:
                skipped += 1
                continue
            bank_hashes.append(guard.fingerprints(im))
        prev = [guard.fingerprints(load(pr/name,sha)) for name,sha in PR_RGB]
        prev += [guard.fingerprints(load(flickr/name,sha)) for name,sha,*_ in DISPLAY]
        result, subjects = [], []
        for token,x,num,label,size,jpg_sha,rgb_sha in ITEMS:
            if f"Figure S. {num}. {label}, underwater photo at" not in text or "Trindade Island, by H. T. Pinheiro." not in text:
                raise ValueError("Caption differs")
            raw = doc.xref_stream_raw(x)
            if digest(raw) != jpg_sha or read_pin(source/"blind"/(token+".jpg"),jpg_sha) != raw:
                raise ValueError("Native object differs")
            rects = page.get_image_rects(x)
            if len(rects) != 1:
                raise ValueError("Ambiguous image placement")
            pix = fitz.Pixmap(doc,x)
            if pix.n != 3 or pix.alpha or (pix.width,pix.height) != size:
                raise ValueError("Native image layout differs")
            rgb = fitz.Pixmap(fitz.csRGB,pix).tobytes("png")
            if digest(rgb) != rgb_sha or read_pin(source/"blind"/(token+".png"),rgb_sha) != rgb:
                raise ValueError("Converted RGB differs")
            orig, conv = v._image(raw), v._image(rgb)
            if orig.size != size or conv.size != size:
                raise ValueError("Native JPEG or RGB mismatch")
            rect = rects[0]
            render = page.get_pixmap(matrix=fitz.Matrix(300/72,300/72),clip=rect,colorspace=fitz.csRGB,alpha=False)
            resized = Image.open(io.BytesIO(render.tobytes("png"))).resize(size,Image.Resampling.BILINEAR)
            a,b = np.asarray(conv,dtype=np.float32),np.asarray(resized,dtype=np.float32)
            interior_error = float(np.abs(a[3:-3,3:-3]-b[3:-3,3:-3]).mean())
            rr = [r[token] for r in reviews]
            if any(r["focal"] != "single_visible" or r["marker"] != "absent" for r in rr):
                raise ValueError("Unexpected reader state")
            for r in rr:
                l,t,R,B = r["bbox"]
                if not (0 <= l < R <= size[0] and 0 <= t < B <= size[1]):
                    raise ValueError("Reader bbox invalid")
            matches = [r for r in rows if r["sha256"] in (jpg_sha,rgb_sha)]
            if len(matches) != 1:
                raise ValueError("Expected one already catalogued asset")
            existing = matches[0]
            if (existing["record_id"] in held or existing["document_sha256"] != PDF
                or existing["document_page"] != 32 or existing["taxon"]["name"] != label
                or existing["rights_state"] != "verified_declared" or existing["voucher"] is not None
                or existing["capture_group"] is not None):
                raise ValueError("Existing provenance inconsistent")
            fingerprints = [guard.fingerprints(im) for im in (orig,conv)]
            subjects.append(fingerprints)
            result.append({"token":token,"figure":num,"xref":x,"source_nominal_label":label,
                           "native_dimensions":list(size),"native_jpeg_sha256":jpg_sha,
                           "converted_rgb_sha256":rgb_sha,
                           "converted_rgb_render_mean_absolute_difference":round(interior_error,4),
                           "two_reader_bbox_iou":round(iou(*[r["bbox"] for r in rr]),4),
                           "exact_registry_matches":len(matches),"existing_source_provenance_matches":True,
                           "existing_in_gallery":existing["record_id"] in gallery_ids,
                           "bank_transformed_candidate_count_any_encoding":sum(any(guard.hash_candidate(f,g) for f in fingerprints) for g in bank_hashes),
                           "previous_noaa_candidate_count_any_encoding":sum(any(guard.hash_candidate(f,g) for f in fingerprints) for g in prev),
                           "disposition":"documentary_unlinked_context","model_eligible":False})
        return {"schema":"finder-trindade-documentary-replay-v1","pdf_sha256":PDF,"plan_sha256":PLAN,"review_sha256":review_pin,
                "repository_records":len(rows),"gallery_records":len(gallery_ids),"bank_decodable_records":len(bank_hashes),"held_assets_not_decoded":len(held),
                "unsupported_nonheld_records":skipped,"prior_documentary_noaa_records":len(prev),
                "results":result,"mutual_copy_candidate":any(guard.hash_candidate(f,g) for f in subjects[0] for g in subjects[1]),
                "original_capture_bytes":False,"same_photographer_location":True,"independence_certified":False,
                "gallery_promotion":False,"training_performed":False,"scientific_validation":False,"fitz_version":fitz.VersionBind}


if __name__ == "__main__":
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:5]),sys.argv[5]),indent=2,sort_keys=True,allow_nan=False))
