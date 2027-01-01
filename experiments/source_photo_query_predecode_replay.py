"""Replay exact known query identities from pinned bank16; never decode pixels."""
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, REG, HOLD, MANIFEST, digest, pin, manifest_rows,
)
from finder_audit import source_photo_upload as u
from finder_audit import source_photo_rights_hold as rights


def run(bank, private_parent):
    with ExitStack() as stack:
        archives={}
        for name, sha in list(ARCHIVES.items())[:3]:
            path=bank/name
            if digest(path.read_bytes())!=sha:
                raise ValueError("Private archive pin mismatch")
            archives[name]=stack.enter_context(ZipFile(path))
        meta=archives["Finder-Acanthurus-bank16-snapshot-metadata.zip"]
        rows=manifest_rows(meta,"registry16.json",REG)["rows"]
        hold_raw=pin(meta,"rights-hold-registry16.json",HOLD)
        held=rights.read_holds(hold_raw,REG,rows)
        linked=rights.linked_digital_tokens(rows,held)
        schools=[x for x in rows if x["modality"]=="natural_underwater_school_context" and x["record_id"] not in linked]
        locators={x["file"]:x for x in json.loads(pin(meta,"restore-snapshot.json",MANIFEST))["originals"]}
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(dir=private_parent)))
        for name,raw in (("registry16.json",pin(meta,"registry16.json",REG)),("holds.json",hold_raw)):
            path=root/name
            path.write_bytes(raw);path.chmod(0o600)
        opt=dict(root=root,registry="registry16.json",registry_pin=REG,boxes="missing.json",boxes_pin="b"*64,
                 holds_file="holds.json",holds_pin=HOLD,dino_weights="missing-dino.bin",dino_config="missing-dino.json",
                 bio_weights="missing-bio.bin",bio_config="missing-bio.json",knowledge=Path("missing"),ledger=Path("missing"),
                 ledger_pin="a"*64,corpus_pin="b"*64,usage=u.r.USAGE)
        counts=Counter()
        def raw_for(row):
            loc=locators[row["file"]]
            raw=pin(archives[loc["archive"]],loc["entry"],row["sha256"])
            if loc["sha256"]!=row["sha256"] or len(raw)!=row["bytes"]:
                raise ValueError("Private original pin mismatch")
            return raw
        with patch.object(u.v,"_image",side_effect=AssertionError("Unexpected pixel decoding")) as decode, \
                patch.object(u.r,"image_info",side_effect=AssertionError("Unexpected format inspection")) as info, \
                patch.object(u.dual,"run",side_effect=AssertionError("Unexpected ranker call")) as rank:
            for row in rows:
                if row["record_id"] not in linked:
                    continue
                # Hash-only access to verify the held exact identity.
                raw=raw_for(row)
                try:
                    u.run(raw,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
                except u.h.NasoFieldError as exc:
                    if "held digital identity" not in str(exc):
                        raise
                    counts["held_exact_query_blocked"]+=1
                else:
                    raise ValueError("Held query passed")
                out=u.run(raw,"unknown","unknown","unknown",None,**opt)
                if out["reason"]!="focal_unclear_or_unknown" or out["intake"]["query_rights_preflight_checked"]:
                    raise ValueError("Unknown triplet must abstain without inspection")
                counts["held_unknown_declaration_abstained"]+=1
            for row in schools:
                out=u.run(raw_for(row),"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
                if (out["reason"]!="source_scene_focal_unclear_or_contextual"
                        or not out["intake"]["query_rights_preflight_checked"] or out["query"] is not None
                        or out["identified_taxon"] is not None):
                    raise ValueError("Known school did not block")
                counts["known_school_exact_query_abstained"]+=1
            decode.assert_not_called();info.assert_not_called();rank.assert_not_called()
        if not linked or not schools:
            raise ValueError("Frozen roster missing a control")
        return {"schema":"finder-source-photo-predecode-real-replay-v1","usage":u.r.USAGE,
                "registry_sha256":REG,"holds_sha256":HOLD,"registry_records":len(rows),
                "counts":dict(counts),"pixel_decodes":0,"format_checks":0,"ranker_calls":0,
                "scientific_validation":False,"training_performed":False,"model_eligible":False,
                "independence_certified":False}


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
