"""Metadata-only rejection replay on the pinned actual bank 16."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, HOLD, digest, pin
from finder_audit import source_photo_genus_contrast as g
from finder_audit import source_photo_catalog_genus_contrast as c
from finder_audit import source_photo_rights_hold as rights


def run(archives, private_parent):
    name = list(ARCHIVES)[2]
    if digest((archives/name).read_bytes()) != ARCHIVES[name]:
        raise ValueError("Private bank metadata archive mismatch")
    with tempfile.TemporaryDirectory(dir=private_parent) as root:
        root = Path(root)
        with ZipFile(archives/name) as z:
            reg = pin(z, "registry16.json", REG)
            holds = pin(z, "rights-hold-registry16.json", HOLD)
        for filename, raw in (("registry.json",reg),("holds.json",holds)):
            outfile=root/filename; outfile.write_bytes(raw); outfile.chmod(0o600)
        rows=json.loads(reg)["rows"]
        held=rights.read_holds(holds,REG,rows)
        linked=rights.linked_digital_tokens(rows,held)
        contexts=rights.linked_digital_tokens(rows,{row["record_id"] for row in rows
                    if row["modality"] in g.r.CONTEXT_MODALITIES})
        if not linked or not contexts-linked:
            raise ValueError("Expected held and contextual identities")
        kw=dict(registry="registry.json",registry_pin=REG,hold_file="holds.json",hold_pin=HOLD)
        common=["--private-root",str(root),"--registry","registry.json","--registry-sha256",REG,
                "--holds","holds.json","--holds-sha256",HOLD,"--query","absent-query.png",
                "--bioclip-weights","absent-weights.bin","--bioclip-config","absent-config.json",
                "--usage",g.r.USAGE]
        held_count=context_count=0
        all_contexts=sorted(contexts-linked)
        # Freeze one context by the lexical private token, never a visual score.
        controls=[(token,"held digital identity") for token in sorted(linked)]
        controls.append((all_contexts[0],"Known documentary context"))
        with patch.object(g.v,"_image",side_effect=AssertionError("Unexpected image decode")) as im, \
                patch.object(g.b,"pinned_inputs",side_effect=AssertionError("Unexpected weights")) as weights, \
                patch.object(g.r,"summarize",side_effect=AssertionError("Unexpected originals audit")) as audit:
            for token,expected in controls:
                query=next(row["sha256"] for row in rows if row["record_id"]==token)
                for mod,extra,options in ((g,(),()),(c,("absent-catalog.json","a"*64),
                                                   ("--catalog","absent-catalog.json","--catalog-sha256","a"*64))):
                    try:
                        mod.run(root,"absent-query.png",query,*extra,"absent-weights.bin",
                                "absent-config.json",g.r.USAGE,**kw)
                    except g.h.NasoFieldError as exc:
                        if expected not in str(exc): raise
                    else:
                        raise ValueError("Pinned identity was not rejected")
                    out,err=io.StringIO(),io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        code=mod.main(common+["--query-sha256",query]+list(options))
                    if code!=2 or out.getvalue() or not err.getvalue():
                        raise ValueError("Expected generic rejection")
                    if token in linked: held_count+=1
                    else: context_count+=1
            im.assert_not_called(); weights.assert_not_called(); audit.assert_not_called()
        return {"schema":"finder-source-photo-genus-hold-replay-v1","usage":g.r.USAGE,
                "registry_sha256":REG,"holds_sha256":HOLD,"registry_records":len(rows),
                "held_records":len(held),"linked_held_records":len(linked),
                "held_api_rejections":held_count,"held_cli_rejections":held_count,
                "context_api_rejections":context_count,"context_cli_rejections":context_count,
                "original_media_present":False,"original_media_audits":0,"image_decodes":0,
                "weights_reads":0,"scientific_validation":False,"training_performed":False,
                "independence_certified":False,"model_eligible":False}


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2))
