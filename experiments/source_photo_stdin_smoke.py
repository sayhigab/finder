"""Local photo-in-memory entry point smoke, not a species benchmark."""
import argparse
import io
import json
import os
import secrets
from pathlib import Path
import subprocess
import sys
import time

from PIL import ImageOps
from finder_audit import source_photo_query as q
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights


def run(root, registry, rp, boxes, bp, holds, hp, weights, config, dual=None):
    ancillary = [registry, boxes, holds, weights, config] + ([] if dual is None else [dual["weights"], dual["config"]])
    with q.v._root_fd(root) as fd:
        obj, gallery, _, _ = s.reviewed_gallery(fd, registry, rp, boxes, bp, ancillary)
        hold_raw = q.v._private_read(fd, holds, rights.MAX_JSON, "rights hold")
        q.v._pin(hold_raw, hp, "rights hold")
        held = rights.read_holds(hold_raw, rp, obj["rows"])
        ids = {row["record_id"] for row in gallery}
        rights.require_all_linked_gallery_held(obj["rows"], held, ids)
        if ids & set(held) or not gallery:
            q.r.fail("Approved gallery missing or held")
        digital = q.c.components(obj["rows"], "digital")
        rejected = {digital[token] for token in held}
        chosen = []
        for row in sorted(obj["rows"], key=lambda row:(row["sha256"],row["record_id"])):
            token = row["record_id"]
            if (token in ids or digital[token] in rejected or row["source_event"] is None
                    or row["photo_credit"] is None or row["rights_state"] != "verified_declared"
                    or row["license"] not in q.r.LICENSES
                    or obj["audit"][token]["state"] != "dev_visual_reviewed"
                    or row["modality"] != "natural_underwater"
                    or row["taxon"]["name"] not in s.TARGETS):
                continue
            filtered, origin = q.filter_gallery(obj["rows"], gallery, row["sha256"])
            _, n, _ = q.supported_gallery(filtered, obj["rows"])
            if n >= q.MIN_TARGET_LABELS and origin == "known_bytes_source_groups_excluded":
                chosen.append(row)
                break
        if not chosen:
            q.r.fail("No prospective development query outside gallery")
        source = chosen[0]
        copy_source = min(gallery, key=lambda row:(row["sha256"],row["record_id"]))
        raw = q.v._private_read(fd, source["file"], q.h.MAX_IMAGE_BYTES, "development source")
        q.v._pin(raw, source["sha256"], "development source")
        copy_raw = q.v._private_read(fd, copy_source["file"], q.h.MAX_IMAGE_BYTES, "copy source")
        q.v._pin(copy_raw, copy_source["sha256"], "copy source")
        buffer = io.BytesIO()
        ImageOps.mirror(q.v._image(copy_raw)).save(buffer, format="PNG")
        altered = buffer.getvalue()
        if q.h._digest(altered) == copy_source["sha256"]:
            q.r.fail("Expected transformed query")
    module = "finder_audit.source_photo_query" if dual is None else "finder_audit.source_photo_dual_query"
    cmd = [sys.executable, "-m", module, "--private-root", str(root),
           "--registry", registry, "--registry-sha256", rp, "--boxes", boxes, "--boxes-sha256", bp,
           "--usage", q.r.USAGE, "--query-stdin"]
    if dual is None:
        cmd += ["--backbone", weights, "--backbone-config", config]
    else:
        cmd += ["--dino-weights", weights, "--dino-config", config,
                "--bioclip-weights", dual["weights"], "--bioclip-config", dual["config"]]
    snapshot = set(root.iterdir())
    results = {}
    for name, content in (("previously_viewed_nongallery", raw), ("mirrored_gallery_copy", altered)):
        start = time.perf_counter()
        result = subprocess.run(cmd, input=content, capture_output=True, timeout=240)
        if result.returncode != 0:
            # Avoid propagating paths or private input bytes on failure.
            q.r.fail("Real stdin entry point failed")
        output = json.loads(result.stdout)
        if (output.get("status") != "abstain" or output.get("confidence") is not None
                or output.get("independence_certified") is not False
                or output.get("copy_screen",{}).get("mode") != "hash_geometry"
                or set(root.iterdir()) != snapshot):
            q.r.fail("Unexpected stdin outcome")
        rows = output["candidates"] if dual is None else [
            item for items in output["candidates"].values() for item in items]
        names = {item["taxon_name"] for item in rows}
        if name == "mirrored_gallery_copy" and (output["reason"] != "digital_copy_candidate_review_required"
                                                or rows):
            q.r.fail("Expected copy-screen abstention")
        results[name] = {"status": output["status"], "reason": output["reason"],
                         "origin": output["origin"], "candidate_count": len(names),
                         "selected_reference_count": output["candidate_reference_assets"],
                         "copy_screen": output["copy_screen"], "query_file_created": False,
                         "seconds": round(time.perf_counter()-start, 3)}
        if dual is not None:
            # The documentary CLI consumes a pin of the actual JSON receipt.
            # No query image is written; the private nominal receipt is
            # removed immediately, including on failed execution.
            token = "receipt-"+secrets.token_hex(16)+".json"
            with q.v._root_fd(root) as fd:
                outfd = os.open(token, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600, dir_fd=fd)
                try:
                    with os.fdopen(outfd, "wb") as receipt:
                        receipt.write(result.stdout)
                    context_cmd = [sys.executable, "-m", "finder_audit.source_photo_candidate_context",
                                   "--private-root", str(root), "--dual-query", token,
                                   "--dual-query-sha256", q.h._digest(result.stdout),
                                   "--knowledge", str(dual["knowledge"]), "--species-ledger", str(dual["ledger"]),
                                   "--ledger-sha256", dual["ledger_pin"], "--corpus-sha256", dual["corpus_pin"]]
                    ctx = subprocess.run(context_cmd, capture_output=True, timeout=240)
                    if ctx.returncode != 0:
                        q.r.fail("Documentary receipt rejected")
                    document = json.loads(ctx.stdout)
                    returned = document["candidates"]
                    facts = [character for candidate in returned for character in candidate["characters"]]
                    if (document["status"] != "abstain" or document["dual_query_reason"] != output["reason"]
                            or document["copy_screen_status"] != output["copy_screen"]["status"]
                            or {candidate["taxon_name"] for candidate in returned} != names
                            or any(character["observed_in_query_photo"] is not None for character in facts)):
                        q.r.fail("Unexpected documentary receipt")
                    results[name]["documentary_context"] = {
                        "candidate_count": len(returned), "character_slots": len(facts),
                        "source_statements": sum(len(character["records"]) for character in facts),
                        "observations_in_query": 0, "reason_preserved": True}
                finally:
                    os.unlink(token, dir_fd=fd)
            if set(root.iterdir()) != snapshot:
                q.r.fail("Unexpected persistent output")
    return {"usage":q.r.USAGE, "entrypoint": "single" if dual is None else "dual_and_documentary_context", "scene_selection":"first_sha_supported_reviewed_non_gallery_and_first_sha_gallery_mirror",
            "registry_sha256":rp,"boxes_sha256":bp,"holds_sha256":hp,
            "gallery_references":len(gallery),"results":results,
            "scientific_validation":False,"model_eligible":False,"training_performed":False,
            "independence_certified":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    for name in ("registry","registry-sha256","boxes","boxes-sha256","holds","holds-sha256","backbone","backbone-config"):
        p.add_argument("--"+name,required=True)
    for name in ("bioclip-weights","bioclip-config","knowledge","species-ledger","ledger-sha256","corpus-sha256"):
        p.add_argument("--"+name)
    a=p.parse_args()
    parts=(a.bioclip_weights,a.bioclip_config,a.knowledge,a.species_ledger,a.ledger_sha256,a.corpus_sha256)
    if any(x is not None for x in parts) and any(x is None for x in parts):
        p.error("Complete dual model and documentary pins required")
    dual = None if parts[0] is None else dict(zip(
        ("weights","config","knowledge","ledger","ledger_pin","corpus_pin"),parts))
    try:
        out=run(a.private_root,a.registry,a.registry_sha256,a.boxes,a.boxes_sha256,
                a.holds,a.holds_sha256,a.backbone,a.backbone_config,dual)
    except (q.h.NasoFieldError,ValueError,OSError,RuntimeError,ImportError,subprocess.TimeoutExpired):
        p.exit(2,"Stdin smoke blocked: private inputs or exact local runtime.\n")
    print(json.dumps(out,indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
