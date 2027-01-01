"""Previously viewed bank16 files: replay source-bound upload dispatch, no model."""
from collections import Counter
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
import subprocess
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from finder_audit import naso_field_views as v
from finder_audit import source_photo_upload as u
from finder_audit import source_photo_query as q
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as holds
from finder_audit import source_photo_registry as r
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows

SCHOOL_ARCHIVE="Finder-NOAA-school-documentary-20270101.zip"
SCHOOL_ARCHIVE_SHA="27c274bb55b77d3f350c99803781ef3328d136dec74c61a4aa9d771be974d2c4"
SCHOOL_SHA="76125f2d22f98036df9560618abd3ad6a668d825a64de1ba0f9034264955d031"
REVIEW_SHA="2e54a26cba3bc0516c8039aac7f6d9bd991694c6feaa4cc5815e8c7a57204830"


class DispatchObserved(Exception):
    pass


def native_png(raw,rect):
    buf=io.BytesIO();v._image(raw).crop(rect).save(buf,format="PNG");return buf.getvalue()


def native_rect(raw,box):
    w,h=v._image(raw).size
    return (box[0]*w//1000,box[1]*h//1000,(box[2]*w+999)//1000,(box[3]*h+999)//1000)


def run(folder,school_path,private_parent):
    with ExitStack() as stack:
        zs={}
        for name,sha in list(ARCHIVES.items())[:3]:
            path=folder/name
            if digest(path.read_bytes())!=sha:raise ValueError("Bank archive pin mismatch")
            zs[name]=stack.enter_context(ZipFile(path))
        if digest(school_path.read_bytes())!=SCHOOL_ARCHIVE_SHA:raise ValueError("School archive pin mismatch")
        school_zip=stack.enter_context(ZipFile(school_path))
        meta=zs["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        obj=manifest_rows(meta,"registry16.json",REG);rows=obj["rows"]
        held=holds.read_holds(pin(meta,"rights-hold-registry16.json",HOLD),REG,rows)
        linked=holds.linked_digital_tokens(rows,held)
        if len(rows)!=85 or len(linked)!=1:raise ValueError("Bank or current hold changed")
        eligible={row['record_id']:row for row in rows if row['record_id'] not in linked and row['modality'] in s.MODALITIES
                  and row['taxon']['rank']=='species' and row['taxon']['name'] in s.LABELS
                  and obj['audit'][row['record_id']]['state'] in s.STATES}
        boxes=s.boxes_manifest(pin(meta,"boxes-rights-hold-registry16.json",BOX),REG,eligible)
        holds.require_all_linked_gallery_held(rows,held,set(boxes));gallery=[eligible[k] for k in sorted(boxes)]
        if len(gallery)!=14:raise ValueError("Gallery changed")
        loc={row['file']:row for row in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        def raw_of(row):
            it=loc[row['file']];raw=pin(zs[it['archive']],it['entry'],row['sha256'])
            if len(raw)!=row['bytes'] or it['sha256']!=row['sha256']:raise ValueError("Original changed")
            return raw
        school=pin(school_zip,"scene.jpg",SCHOOL_SHA)
        matching=[row for row in rows if row['sha256']==SCHOOL_SHA]
        if len(matching)!=1 or matching[0]['modality']!='natural_underwater_school_context' or raw_of(matching[0])!=school:
            raise ValueError("School source duplicate reconciliation changed")
        reviews=json.loads(pin(school_zip,"manifest.json",REVIEW_SHA))["reviews"]
        # Use preexisting paired boxes, matched exclusively by unique IoU70.
        from finder_audit.source_photo_scene_preflight import _matches
        pairs=[(a['box'],b['box']) for a in reviews[0]['candidates'] for b in reviews[1]['candidates'] if _matches(a['box'],b['box'])]
        if len(pairs)!=3 or len({tuple(a) for a,b in pairs})!=3 or len({tuple(b) for a,b in pairs})!=3:
            raise ValueError("Frozen scene pair matching changed")
        positive=[row for row in gallery if row['modality']=='natural_underwater'][:2]
        if len(positive)!=2:raise ValueError("Insufficient existing focal examples")
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(dir=private_parent)))
        for name,sha in (("registry16.json",REG),("boxes-rights-hold-registry16.json",BOX),("rights-hold-registry16.json",HOLD)):
            p=root/name;p.write_bytes(pin(meta,name,sha));p.chmod(0o600)
        opt=dict(root=root,registry="registry16.json",registry_pin=REG,boxes="boxes-rights-hold-registry16.json",boxes_pin=BOX,
                 holds_file="rights-hold-registry16.json",holds_pin=HOLD,dino_weights="not_loaded.bin",dino_config="not_loaded.json",
                 bio_weights="not_loaded2.bin",bio_config="not_loaded2.json",knowledge=Path("not_loaded"),ledger=Path("not_loaded"),
                 ledger_pin="a"*64,corpus_pin="b"*64,usage=r.USAGE)
        result=Counter();reasons=Counter();origins=Counter();exclusions=Counter()
        def dispatch(*args):
            # No fake model receipt; stop precisely at real upload dispatch.
            data,sha,box=args[-3],args[6],args[13]
            if sha!=None and digest(data)!=sha:raise ValueError("Dispatched SHA mismatch")
            captured.append((data,sha,box))
            raise DispatchObserved
        def call(raw,source=None,rect=None,source_focal=None,pose="lateral"):
            captured.clear();kwargs={} if source is None else dict(source_raw=source,source_pin=digest(source),source_rect=rect,source_focal=source_focal)
            with patch.object(u.dual,"run",side_effect=dispatch),patch.object(u.context,"from_receipt_bytes",side_effect=AssertionError("Unexpected documentary call")):
                try:return u.run(raw,"unambiguous",pose,"absent",[0,0,1000,1000],query_pin=digest(raw),**opt,**kwargs)
                except DispatchObserved:return None
        captured=[]
        source_file=root/"school-source.jpg";source_file.write_bytes(school);source_file.chmod(0o600)
        for a,b in pairs:
            rect=(min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3]))
            crop=native_png(school,rect)
            if call(crop) is not None or captured[0][0]!=crop:raise ValueError("Unbound counterfactual did not dispatch")
            result['school_unbound_counterfactual_dispatches']+=1
            for focal in ('context_only','unambiguous'):
                out=call(crop,school,rect,focal)
                if captured or out['reason']!='source_scene_focal_unclear_or_contextual' or out['query'] is not None or out['identified_taxon'] is not None:
                    raise ValueError("School context reached dispatch")
                result['school_bound_blocked']+=1;reasons[out['reason']]+=1
            # Exercise the actual CLI and its private-file path, not just
            # the Python dispatch function. No model files are available.
            flags=[sys.executable,"-m","finder_audit.source_photo_upload","--private-root",str(root),
                   "--registry",opt["registry"],"--registry-sha256",REG,"--boxes",opt["boxes"],"--boxes-sha256",BOX,
                   "--holds",opt["holds_file"],"--holds-sha256",HOLD,"--dino-weights",opt["dino_weights"],"--dino-config",opt["dino_config"],
                   "--bioclip-weights",opt["bio_weights"],"--bioclip-config",opt["bio_config"],"--knowledge",str(opt["knowledge"]),
                   "--species-ledger",str(opt["ledger"]),"--ledger-sha256",opt["ledger_pin"],"--corpus-sha256",opt["corpus_pin"],
                   "--usage",r.USAGE,"--focal","unambiguous","--pose","lateral","--marker","absent","--query-box","0","0","1000","1000",
                   "--query-sha256",digest(crop),"--source-file",source_file.name,"--source-sha256",SCHOOL_SHA,
                   "--source-rect",*map(str,rect),"--source-focal","unambiguous"]
            proc=subprocess.run(flags,input=crop,capture_output=True,check=True)
            cli=json.loads(proc.stdout)
            if cli["reason"]!="source_scene_focal_unclear_or_contextual" or cli["query"] is not None or cli["documentary_context"] is not None:
                raise ValueError("Source-backed CLI did not abstain")
            result["school_cli_bound_abstentions"]+=1
        for row in positive:
            source=raw_of(row);rect=native_rect(source,boxes[row['record_id']]);crop=native_png(source,rect)
            original_readings=next(x["readings"] for x in json.loads(pin(meta,"boxes-rights-hold-registry16.json",BOX))["rows"] if x["record_id"]==row["record_id"])
            pose="oblique" if any(x["pose"]=="oblique" for x in original_readings) else "lateral"
            if call(crop,pose=pose) is not None or captured[0][0]!=crop:raise ValueError("Unbound positive did not dispatch")
            _,raw_pin,_=captured[0];old,old_origin=q.filter_gallery(rows,gallery,raw_pin)
            if call(crop,source,rect,'unambiguous',pose=pose) is not None:raise ValueError("Bound positive failed dispatch")
            data,pin_value,box=captured[0];new,new_origin=q.filter_gallery(rows,gallery,pin_value)
            if data!=source or pin_value!=row['sha256'] or old_origin!='unknown_not_certified' or new_origin!='known_bytes_source_groups_excluded':
                raise ValueError("Original context identity not retained")
            if any(rr['record_id']==row['record_id'] for rr in new):raise ValueError("Self remained in known source gallery")
            result['focal_unbound_dispatches']+=1;result['focal_bound_dispatches']+=1
            origins['unbound:'+old_origin]+=1;origins['bound:'+new_origin]+=1
            exclusions[str(len(old)-len(new))]+=1
        # Check held source policy without decoding held pixels, using one
        # unrelated already-generated crop as adversarial input.
        held_source=raw_of(next(row for row in rows if row['record_id'] in linked))
        with patch.object(u.v,"_image",side_effect=AssertionError("Held source reached image decode")):
            try:call(crop,held_source,rect,'unambiguous')
            except u.h.NasoFieldError:result['held_source_blocked_before_decode']+=1
            else:raise ValueError("Held source accepted")
        return {"schema":"finder-source-photo-bound-crop-real-replay-v1","usage":r.USAGE,
                "registry_sha256":REG,"boxes_sha256":BOX,"holds_sha256":HOLD,
                "school_exact_prior_registry_matches":len(matching),"gallery_metadata_assets":len(gallery),
                "dispatch_only_no_ranker":True,"model_eligible":False,"training_performed":False,
                "scientific_validation":False,"independence_certified":False,"identified_taxon":None,
                "counts":dict(result),"block_reasons":dict(reasons),"origin_counts":dict(origins),
                "additional_declared_provenance_exclusions_per_focal":dict(exclusions)}


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3])),sort_keys=True,indent=2,allow_nan=False))
