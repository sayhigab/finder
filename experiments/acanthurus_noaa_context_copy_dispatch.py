"""Real context-copy dispatch replay; model-artifact prerequisite isolated, no model calls."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import ARCHIVES,MANIFEST,REG,digest,pin,manifest_rows
from experiments.acanthurus_noaa_context_copy_replay import variants,encode,DISPLAY
from experiments.source_photo_upload_real_smoke import LEDGER_PIN
# Current complete corpus pinned after checking the older example drifted.
CORPUS_PIN="e90ec351c83b1639290dedfb42b0610433a6131a154edbbb1e986e691f33a1f0"
from finder_audit import source_photo_upload as u, source_photo_query as q, source_photo_dual_query as dual
from finder_audit import source_photo_registry as r, source_photo_rights_hold as rights

RP="fd6debad7996691506656d1435d4fe12cc196d2ec11d51b66c8771936a4994b9"
HP="2176ab1ca91fdc4346ea4d43e8683f5b5c5a0e9c8a037d1fa1b073a97749bb9f"
BP="66b75594f899b832a7afc6b704eb968c4e701c80375b7c2d418e417116b854aa"
NAMES=("registry17-context.json","holds17-context.json","boxes17-context.json")

def run(bank,source,private_parent,knowledge):
    with ExitStack() as stack:
        archives={}
        for name,sha in list(ARCHIVES.items())[:3]:
            p=bank/name
            if digest(p.read_bytes())!=sha:
                raise ValueError("Bank archive mismatch")
            archives[name]=stack.enter_context(ZipFile(p))
        meta=archives["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        old=manifest_rows(meta,"registry16.json",REG)["rows"]
        loc={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(dir=private_parent)))
        def put(name,raw):
            p=root/name;p.write_bytes(raw);p.chmod(0o600)
        for name,sha in zip(NAMES,(RP,HP,BP)):
            raw=(source/"bank17-context"/name).read_bytes()
            if digest(raw)!=sha:
                raise ValueError("Context metadata mismatch")
            put(name,raw)
        registry=json.loads((root/NAMES[0]).read_bytes())
        held=rights.linked_digital_tokens(registry["rows"],rights.read_holds((root/NAMES[1]).read_bytes(),RP,registry["rows"]))
        prohibited={row["sha256"] for row in registry["rows"] if row["record_id"] in held}
        for row in old:
            item=loc[row["file"]]
            raw=pin(archives[item["archive"]],item["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:raise ValueError("Original mismatch")
            put(row["file"],raw)
        samples=[]
        for i,(name,sha,_,_) in enumerate(DISPLAY):
            raw=(source/name).read_bytes()
            if digest(raw)!=sha:raise ValueError("Display mismatch")
            put(name,raw)
            for label,img,fmt,quality in variants(r.v._image(raw),focal=i==1):
                if (i,label) in ((0,"center40"),(1,"native_focal"),(1,"mirror")):
                    samples.append((i+1,label,encode(img,fmt,quality)))
        if len(samples)!=3:raise ValueError("Prospective representative sample mismatch")
        # DINO config/weights placeholders are ONLY for the test of dispatch.
        put("dummy-config.json",b"config");put("dummy-weights.bin",b"weights")
        orig_info,orig_image=r.image_info,r.v._image
        def no_held_info(raw):
            if digest(raw) in prohibited:raise AssertionError("Held info attempt")
            return orig_info(raw)
        def no_held_image(raw,*args,**kw):
            if digest(raw) in prohibited:raise AssertionError("Held decoder attempt")
            return orig_image(raw,*args,**kw)
        opts=dict(root=root,registry=NAMES[0],registry_pin=RP,boxes=NAMES[2],boxes_pin=BP,
                  holds_file=NAMES[1],holds_pin=HP,dino_weights="dummy-weights.bin",dino_config="dummy-config.json",
                  bio_weights="dummy-bio.bin",bio_config="dummy-bio.json",knowledge=knowledge,
                  ledger=knowledge/"taxonomy-identities.json",ledger_pin=LEDGER_PIN,corpus_pin=CORPUS_PIN,usage=r.USAGE)
        results=[]
        with patch.object(r,"image_info",side_effect=no_held_info),patch.object(r.v,"_image",side_effect=no_held_image), \
             patch.object(dual.cache,"pinned_models",return_value=(None,None,None,None)), \
             patch.object(q,"CONFIG_SHA256",digest(b"config")),patch.object(q.h,"_validate_backbone_config_bytes"), \
             patch.object(q.h,"_validate_backbone_weight_bytes"), \
             patch.object(dual.b,"runtime",side_effect=AssertionError("Unexpected BioCLIP runtime")), \
             patch.object(q.h,"load_backbone_bytes",side_effect=AssertionError("Unexpected DINO encoder")):
            for index,label,raw in samples:
                direct=dual.run(root,NAMES[0],RP,NAMES[2],BP,None,None,"dummy-weights.bin","dummy-config.json",
                                "dummy-bio.bin","dummy-bio.json",r.USAGE,query_box=[0,0,1000,1000],
                                copy_guard="hash_geometry",input_bytes=raw,holds_file=NAMES[1],holds_pin=HP)
                single=q.run(root,NAMES[0],RP,NAMES[2],BP,None,None,"dummy-weights.bin","dummy-config.json",
                             r.USAGE,query_box=[0,0,1000,1000],copy_guard="hash_geometry",input_bytes=raw,
                             holds_file=NAMES[1],holds_pin=HP)
                for result in (direct,single):
                    if (result["reason"]!="digital_copy_candidate_review_required" or
                        result["copy_screen"]["status"]!="no_candidates" or
                        result["context_copy_screen"]["status"]!="review_required" or result["candidate_reference_assets"]!=0):
                        raise ValueError("Transformed context was not blocked")
                # Validate the actual dual receipt against strict documentary rules.
                if u.context.nominal_names(direct)!=[]:raise ValueError("Unexpected names")
                # Full upload + documentary corpus check on the focal crop.
                if label=="native_focal":
                    out=u.run(raw,"unambiguous","lateral","absent",[0,0,1000,1000],**opts)
                    if (out["reason"]!="digital_copy_candidate_review_required"
                            or out["documentary_context"]["context_copy_screen_status"]!="review_required"
                            or out["documentary_context"]["candidates"]):
                        raise ValueError("Upload escaped context gate")
                results.append({"context_ordinal":index,"transform":label,"query_sha256":digest(raw),
                                "gallery_candidates":direct["copy_screen"]["candidate_reference_assets"],
                                "context_candidates":direct["context_copy_screen"]["candidate_reference_assets"],
                                "context_geometry_candidates":direct["context_copy_screen"]["geometry_candidates"],
                                "dual_blocked":True,"dino_blocked":True,"upload_documentary_blocked":True if label=="native_focal" else None})
        return {"schema":"finder-noaa-context-copy-dispatch-replay-v1","registry_sha256":RP,"holds_sha256":HP,
                "boxes_sha256":BP,"corpus_sha256":CORPUS_PIN,"ledger_sha256":LEDGER_PIN,"results":results,"held_assets_not_decoded":len(held),
                "encoder_calls":0,"model_artifact_preconditions_stubbed":True,"copy_screen_mocked":False,
                "training_performed":False,"scientific_validation":False,"model_eligible":False,"independence_certified":False}

if __name__=="__main__":
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),indent=2,sort_keys=True))
