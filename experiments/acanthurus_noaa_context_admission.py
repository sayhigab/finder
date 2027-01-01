"""Rebuild a documentary-only bank supplement and exercise the actual gates."""
from contextlib import ExitStack
from collections import Counter
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, HOLD, MANIFEST, BOX, digest, pin, manifest_rows,
)
from experiments.acanthurus_noaa_flickr_replay import DISPLAY
from finder_audit import source_photo_registry as r, source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights, source_photo_upload as u
from finder_audit import source_photo_query as q, source_photo_dual_query as dual

REVIEW_PIN = "7e8ded03fe4654968bf793b5ef3836a383030a72b1dbccc4538e8e7904287254"
ATTRIBUTION_PIN = "847c38ba6897d7aea70d290e4a1eb895da0ba0c57488e36b80dcf89ced29f73d"
SOURCES = (
    ("P", "9730831687", "5449/9730831687_4d8fb8b6e3_b.jpg", "NOAA CCMA Biogeography Team",
     "Acanthurus coeruleus", "species", ["scene label only; capture date conflict"]),
    ("Q", "9730770753", "2838/9730770753_4604e7d5ae_b.jpg", "D. Dwayne Meadows, NOAA/NMFS/OPR",
     "Acanthurus", "genus", ["mixed caption: A. coeruleus and historical A. bahianus; no individual link",
                             "actual capture event unknown"]),
)

def encoded(obj):
    return (r.h._canonical(obj)+"\n").encode()

def put(root, name, raw):
    p=root/name
    p.write_bytes(raw);p.chmod(0o600)
    return digest(raw)

def run(bank, source, private_parent, output):
    with ExitStack() as stack:
        archives={}
        for name,sha in list(ARCHIVES.items())[:3]:
            p=bank/name
            if digest(p.read_bytes())!=sha:
                raise ValueError("Frozen archive mismatch")
            archives[name]=stack.enter_context(ZipFile(p))
        meta=archives["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        original=manifest_rows(meta,"registry16.json",REG)
        rows=original["rows"]
        held=rights.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,rows)
        linked=rights.linked_digital_tokens(rows,held)
        inspections={token:original["audit"][token]["image"] for token in linked}
        loc={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(dir=private_parent)))
        for row in rows:
            item=loc[row["file"]]
            raw=pin(archives[item["archive"]],item["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:
                raise ValueError("Original size mismatch")
            put(root,row["file"],raw)
        review_raw=(source/"review.json").read_bytes()
        if digest(review_raw)!=REVIEW_PIN or digest((source/"SOURCES.txt").read_bytes())!=ATTRIBUTION_PIN:
            raise ValueError("Documentary attribution/review pin mismatch")
        review=json.loads(review_raw)
        added=[]
        for (key,id_,cdn,credit,name,rank,unknowns),(filename,sha,_,_) in zip(SOURCES,DISPLAY):
            raw=(source/filename).read_bytes()
            if digest(raw)!=sha or any(row["sha256"]==sha for row in rows):
                raise ValueError("New display bytes mismatch or exact duplicate")
            put(root,filename,raw)
            page="https://www.flickr.com/photos/noaaphotolib/"+id_+"/"
            item={"record_id":"noaa-reef-"+id_,"file":filename,"sha256":sha,"bytes":len(raw),
                  "source_page":page,"asset_url":"https://live.staticflickr.com/"+cdn,
                  "document_url":None,"document_sha256":None,"document_page":None,"panel":None,
                  "photo_credit":credit,"license":"CC-BY-2.0","license_url":r.LICENSES["CC-BY-2.0"],
                  "license_evidence":"Exact NOAA Flickr display asset; source page linked CC BY 2.0",
                  "rights_evidence_url":page,"rights_state":"verified_declared",
                  "taxon":{"name":name,"rank":rank,"reference":page,"basis":"source_label_only"},
                  "modality":r.UNLINKED_CONTEXT,"source_event":None,"voucher":None,
                  "capture_group":None,"duplicate_group":None,
                  "reviews":[{"reviewer":"blind-"+reader,"method":"ai_assisted",
                              "observations":review[key][reader]["body"],
                              "unknowns":unknowns+["individual identity not verified"]} for reader in ("a","b")]}
            r.check_row(item);added.append(item)
        all_rows=sorted(rows+added,key=lambda row:row["record_id"])
        with r.v._root_fd(root) as fd:
            # The held historical asset is hashed but never passed to a decoder.
            if r.summarize(fd,rows,historical_inspections=inspections)!=original["audit"]:
                raise ValueError("Old audit drift")
            audit=r.summarize(fd,all_rows,historical_inspections=inspections)
        if any(audit[row["record_id"]]!=original["audit"][row["record_id"]] for row in rows):
            raise ValueError("Old dispositions changed")
        if any(audit[row["record_id"]]["state"]!="contextual_visual_reviewed" for row in added):
            raise ValueError("New context disposition incorrect")
        new=encoded({"schema":r.REGISTRY,"usage":r.USAGE,"rows":all_rows,"audit":audit})
        rp=put(root,"registry17-context.json",new)
        hold=json.loads(pin(meta,"rights-hold-registry16.json",HOLD));hold["registry_sha256"]=rp
        hp=put(root,"holds17-context.json",encoded(hold))
        box=json.loads(pin(meta,"boxes-rights-hold-registry16.json",BOX));box["registry_sha256"]=rp
        bp=put(root,"boxes17-context.json",encoded(box))
        names=["registry17-context.json","boxes17-context.json","holds17-context.json"]
        with r.v._root_fd(root) as fd:
            _,gallery,boxes,_=s.reviewed_gallery(fd,names[0],rp,names[1],bp,names,names[2],hp)
        if len(gallery)!=14 or set(boxes)!={x["record_id"] for x in box["rows"]}:
            raise ValueError("Frozen gallery changed")
        options=dict(root=root,registry=names[0],registry_pin=rp,boxes=names[1],boxes_pin=bp,
                     holds_file=names[2],holds_pin=hp,dino_weights="missing-dino.bin",
                     dino_config="missing-dino.json",bio_weights="missing-bio.bin",bio_config="missing-bio.json",
                     knowledge=Path("missing"),ledger=Path("missing"),ledger_pin="a"*64,corpus_pin="b"*64,usage=r.USAGE)
        counts=Counter()
        with patch.object(r.v,"_image",side_effect=AssertionError("Unexpected decoded query")),              patch.object(r,"image_info",side_effect=AssertionError("Unexpected format inspection")),              patch.object(u.dual,"run", wraps=dual.run) as dispatched:
            for row in added:
                raw=(source/row["file"]).read_bytes()
                out=u.run(raw,"unambiguous","lateral","absent",[0,0,1000,1000],**options)
                if out["reason"]!="source_scene_focal_unclear_or_contextual" or out["query"] is not None:
                    raise ValueError("Context upload escaped")
                counts["exact_upload_abstained"]+=1
                for fn, params in ((q.run,(None,row["sha256"],"missing-dino.bin","missing-dino.json",r.USAGE)),
                                   (dual.run,(None,row["sha256"],"missing-dino.bin","missing-dino.json",
                                              "missing-bio.bin","missing-bio.json",r.USAGE))):
                    try:
                        fn(root,names[0],rp,names[1],bp,*params,input_bytes=raw)
                    except r.h.NasoFieldError as exc:
                        if "without individual linkage" not in str(exc):
                            raise
                    else:
                        raise ValueError("Direct query escaped")
                    counts["direct_queries_blocked"]+=1
            if dispatched.call_count!=2:
                raise ValueError("Upload unexpectedly dispatched")
        raw=(source/added[1]["file"]).read_bytes()
        rect=[523,145,771,428];crop=r.v._image(raw).crop(rect)
        buf=io.BytesIO();crop.save(buf,"PNG")
        with patch.object(u.dual,"run",side_effect=AssertionError("Unexpected bound ranking")):
            out=u.run(buf.getvalue(),"unambiguous","lateral","absent",[0,0,1000,1000],**options,
                      source_raw=raw,source_pin=added[1]["sha256"],source_rect=rect,source_focal="unambiguous")
            if out["reason"]!="source_scene_focal_unclear_or_contextual" or out["query"] is not None:
                raise ValueError("Mixed caption crop escaped")
            counts["native_bound_crop_abstained"]+=1
        if output.exists():
            raise ValueError("Refuse metadata overwrite")
        output.mkdir(mode=0o700)
        for name in names:
            put(output,name,(root/name).read_bytes())
        return {"schema":"finder-acanthurus-context-admission-replay-v1","previous_registry_sha256":REG,
                "new_registry_sha256":rp,"new_holds_sha256":hp,"new_boxes_sha256":bp,
                "previous_rows":len(rows),"new_rows":len(all_rows),"new_context_only_assets":len(added),
                "previous_audit_unchanged":True,"frozen_gallery_rows":len(gallery),
                "held_originals_not_decoded":len(linked),"counts":dict(counts),
                "independence_certified":False,"scientific_validation":False,"training_performed":False,
                "model_eligible":False,"gallery_promotion":False,"encoder_calls":0}

if __name__=="__main__":
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2))
