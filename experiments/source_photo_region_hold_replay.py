"""Replay real frozen rights-hold metadata without opening any photo or encoder."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, digest, pin
from finder_audit import source_photo_region_query as query
from finder_audit import source_photo_rights_hold as rights


def run(metadata_zip, private_parent):
    metadata_name = "Finder-Acanthurus-bank16-snapshot-metadata.zip"
    if digest(metadata_zip.read_bytes()) != ARCHIVES[metadata_name]:
        raise ValueError("Private bank metadata archive pin mismatch")
    with ZipFile(metadata_zip) as archive, tempfile.TemporaryDirectory(dir=private_parent) as tmp:
        root = Path(tmp)
        files = {"registry.json": pin(archive, "registry16.json", REG),
                 "boxes.json": pin(archive, "boxes-rights-hold-registry16.json", BOX),
                 "holds.json": pin(archive, "rights-hold-registry16.json", HOLD)}
        for name, raw in files.items():
            (root / name).write_bytes(raw)
            (root / name).chmod(0o600)
        rows = json.loads(files["registry.json"])["rows"]
        held = rights.read_holds(files["holds.json"], REG, rows)
        linked = rights.linked_digital_tokens(rows, held)
        if not linked:
            raise ValueError("Frozen metadata lacks a held digital identity")
        args = dict(root=root, registry="registry.json", registry_pin=REG, boxes_file="boxes.json", boxes_pin=BOX,
                    regions_file="intentionally-absent-regions.json", regions_pin="a"*64,
                    review_file="challenge.json", weights="intentionally-absent-weights.safetensors",
                    config="intentionally-absent-config.json", usage=query.r.USAGE, hold_file="holds.json", hold_pin=HOLD)
        blocked = 0
        with patch.object(query.r, "summarize", side_effect=AssertionError("Unexpected original audit")) as audit, \
                patch.object(query.r, "image_info", side_effect=AssertionError("Unexpected format inspection")) as info, \
                patch.object(query.p, "read_focal", side_effect=AssertionError("Unexpected focal crop")) as focal, \
                patch.object(query.h, "load_backbone_bytes", side_effect=AssertionError("Unexpected encoder")) as model:
            for row in rows:
                if row["record_id"] not in linked:
                    continue
                # Deliberately only an identity probe, NOT a declaration of an
                # anatomical review or a valid regional query. The hold must
                # win before any regional or image files could be accessed.
                raw = json.dumps({"original_sha256": row["sha256"]}).encode()
                (root / "challenge.json").write_bytes(raw)
                (root / "challenge.json").chmod(0o600)
                review_pin = digest(raw)
                for policy in query.POLICIES:
                    try:
                        query.run(**args, review_pin=review_pin, region_policy=policy)
                    except query.h.NasoFieldError as exc:
                        if "held digital identity" not in str(exc):
                            raise
                    else:
                        raise ValueError("Held metadata identity passed")
                    cmd = ["--private-root", str(root), "--registry", "registry.json", "--registry-sha256", REG,
                           "--boxes", "boxes.json", "--boxes-sha256", BOX,
                           "--regions", args["regions_file"], "--regions-sha256", args["regions_pin"],
                           "--query-review", "challenge.json", "--query-review-sha256", review_pin,
                           "--backbone", args["weights"], "--backbone-config", args["config"],
                           "--usage", query.r.USAGE, "--holds", "holds.json", "--holds-sha256", HOLD,
                           "--region-policy", policy]
                    out, err = io.StringIO(), io.StringIO()
                    with redirect_stdout(out), redirect_stderr(err):
                        status = query.main(cmd)
                    if status != 2 or out.getvalue() or err.getvalue() != "Region query blocked: invalid private challenge, gallery, pins, or local encoder.\n":
                        raise ValueError("Regional CLI rejection changed")
                    blocked += 1
            audit.assert_not_called(); info.assert_not_called(); focal.assert_not_called(); model.assert_not_called()
        return {"schema": "finder-source-photo-region-hold-real-replay-v1", "usage": query.r.USAGE,
                "registry_sha256": REG, "boxes_sha256": BOX, "holds_sha256": HOLD,
                "registry_records": len(rows), "held_records": len(held), "linked_held_records": len(linked),
                "region_policies": list(query.POLICIES), "held_identity_probes_blocked": blocked,
                "api_rejections": blocked, "cli_rejections": blocked,
                "original_audits": 0, "format_inspections": 0, "focal_crops": 0, "encoder_calls": 0,
                "photo_bytes_loaded": 0, "scientific_validation": False, "training_performed": False,
                "model_eligible": False, "independence_certified": False}


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True, indent=2))
