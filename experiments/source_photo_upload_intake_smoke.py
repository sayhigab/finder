"""Replay real prior focal declarations; exercise CLI abstention without loading models."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from experiments import acanthurus_historical_satellite_compare as wave
from finder_audit import source_photo_upload as upload
from finder_audit import source_photo_retrieval as retrieval
from finder_audit import source_photo_rights_hold as holds


def run(bank, b_archive, cd_archive):
    paths = [bank/name for name in list(wave.ARCHIVES)[:3]]+[b_archive, cd_archive]
    with ExitStack() as stack:
        archives = {}
        for (name, sha), path in zip(wave.ARCHIVES.items(), paths):
            if wave.digest(path.read_bytes()) != sha:
                raise ValueError("Private development archive pin mismatch")
            archives[name] = stack.enter_context(ZipFile(path))
        meta = archives[paths[2].name]
        reg = wave.manifest_rows(meta, "registry16.json", wave.REG)
        hold = holds.read_holds(wave.pin(meta,"rights-hold-registry16.json",wave.HOLD),wave.REG,reg["rows"])
        eligible = {row["record_id"]:row for row in reg["rows"]
                    if row["record_id"] not in hold and row["modality"] in retrieval.MODALITIES
                    and reg["audit"][row["record_id"]]["state"] in retrieval.STATES
                    and row["taxon"]["name"] in retrieval.LABELS}
        box_raw = wave.pin(meta,"boxes-rights-hold-registry16.json",wave.BOX)
        boxes = retrieval.boxes_manifest(box_raw,wave.REG,eligible)
        reviewed = {row["record_id"]:row["readings"][0] for row in json.loads(box_raw)["rows"]}
        holds.require_all_linked_gallery_held(reg["rows"],hold,set(boxes))
        manifest = json.loads(wave.pin(meta,"restore-snapshot.json",wave.MANIFEST))
        locators = {x["file"]:x for x in manifest["originals"]}
        if len(boxes)!=14 or len(hold)!=1 or len(reg["rows"])!=85:
            raise ValueError("Frozen declared gallery changed")
        counts=Counter()
        for token, box in boxes.items():
            row=eligible[token]
            loc=locators[row["file"]]
            if loc["sha256"]!=row["sha256"] or loc["bytes"]!=row["bytes"]:
                raise ValueError("Frozen gallery locator mismatch")
            raw=wave.pin(archives[loc["archive"]],loc["entry"],row["sha256"])
            if len(raw)!=row["bytes"]:
                raise ValueError("Frozen gallery bytes mismatch")
            # Use the existing first declaration and the previously frozen
            # two-reader union box, not a new reader.
            read = reviewed[token]
            outcome=upload.assess(raw,read["focal"],read["pose"],
                                  "present" if read["visible_label_or_marker"] else "absent",box)
            counts[outcome]+=1
        if counts != {"declared_focal_geometry_pass":14}:
            raise ValueError("Unexpected focal declaration replay")
        blocked=Counter()
        for name, reg_pin in zip(list(wave.ARCHIVES)[-2:],wave.SAT_PINS):
            z=archives[name]
            sat=wave.manifest_rows(z,"registry1.json",reg_pin)
            for row in sat["rows"]:
                if wave.CATEGORIES[row["record_id"]]!="unresolved_focal":
                    continue
                if row["rights_state"]!="verified_declared":
                    raise ValueError("Satellite rights changed")
                raw=wave.pin(z,row["file"],row["sha256"])
                if len(raw)!=row["bytes"]:
                    raise ValueError("Satellite bytes changed")
                # These nonexistent artifacts prove the intake branch never
                # attempts to access an encoder or documentary store.
                cmd=[sys.executable,"-m","finder_audit.source_photo_upload",
                     "--usage",upload.r.USAGE,"--private-root","/nonexistent-finder-dev",
                     "--focal","context_only","--pose","unknown","--marker","unknown",
                     "--query-sha256",row["sha256"]]
                for key in ("registry","boxes","holds","dino-weights","dino-config","bioclip-weights",
                            "bioclip-config","knowledge","species-ledger"):
                    cmd+=["--"+key,"nonexistent"]
                for key in ("registry-sha256","boxes-sha256","holds-sha256","ledger-sha256","corpus-sha256"):
                    cmd+=["--"+key,"0"*64]
                out=subprocess.run(cmd,input=raw,capture_output=True,timeout=30)
                if out.returncode!=0 or out.stderr:
                    raise ValueError("Real private upload intake CLI failed")
                result=json.loads(out.stdout)
                if (result["status"]!="abstain" or result["query"] is not None
                        or result["documentary_context"] is not None or result["identified_taxon"] is not None
                        or row["sha256"] in out.stdout.decode() or result["intake"]["fish_presence_verified"] is not False):
                    raise ValueError("Unexpected real focal abstention")
                blocked[result["reason"]]+=1
        if blocked != {"focal_unclear_or_unknown":5}:
            raise ValueError("Unexpected unresolved focal replay")
    return {"usage":upload.r.USAGE,"reviewed_geometry_replay":dict(counts),
            "real_stdin_blocked":dict(blocked),"encoder_execution_performed":False,
            "identity_verified":False,"scientific_validation":False,"model_eligible":False,
            "training_performed":False,"independence_certified":False}


if __name__=="__main__":
    if len(sys.argv)!=4:
        raise SystemExit("Usage: python -m experiments.source_photo_upload_intake_smoke BANK B_ARCHIVE CD_ARCHIVE")
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
