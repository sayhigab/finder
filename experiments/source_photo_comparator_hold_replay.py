"""Test the current legacy comparator rights gates on the pinned private bank."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin
from finder_audit import source_photo_archive_restore as restore
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_bioclip as b
from finder_audit import source_photo_parts as p
from finder_audit import source_photo_palette as palette
from finder_audit import source_photo_bioclip_trait as trait
from finder_audit import source_photo_rights_hold as rights


def run(archives, private_parent):
    names = list(ARCHIVES)[:3]
    for name in names:
        if digest((archives / name).read_bytes()) != ARCHIVES[name]:
            raise ValueError("Private bank archive pin mismatch")
    with tempfile.TemporaryDirectory(dir=private_parent) as temp:
        source = Path(temp) / "input"; source.mkdir(mode=0o700)
        output = Path(temp) / "output"; output.mkdir(mode=0o700)
        with ZipFile(archives / names[2]) as z:
            files = {name: pin(z, name, sha) for name, sha in (
                ("registry16.json", REG), ("boxes-rights-hold-registry16.json", BOX),
                ("rights-hold-registry16.json", HOLD), ("restore-snapshot.json", MANIFEST))}
        for name, raw in files.items():
            (source / name).write_bytes(raw); (source / name).chmod(0o600)
        for name in names[:2]:
            shutil.copyfile(archives / name, source / name); (source / name).chmod(0o600)
        rows = json.loads(files["registry16.json"])["rows"]
        held = rights.read_holds(files["rights-hold-registry16.json"], REG, rows)
        linked = rights.linked_digital_tokens(rows, held)
        if not linked:
            raise ValueError("No held identity in bank")
        base = ["--private-root", str(source), "--registry", "registry16.json", "--registry-sha256", REG,
                "--boxes", "boxes-rights-hold-registry16.json", "--boxes-sha256", BOX]
        hold = ["--holds", "rights-hold-registry16.json", "--holds-sha256", HOLD]
        regions = ["--regions", "absent-regions.json", "--regions-sha256", "a"*64]
        dino = ["--backbone", "absent-dino.safetensors", "--backbone-config", "absent-dino.json"]
        bio = ["--bioclip-weights", "absent-bio.bin", "--bioclip-config", "absent-bio.json"]
        usage = ["--usage", s.r.USAGE]
        missing = invalid = direct = 0
        def blocked(mod, args, *, parse=False):
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                try:
                    code = mod.main(args)
                except SystemExit as exc:
                    if not parse: raise
                    code = exc.code
            if code != 2 or out.getvalue() or not err.getvalue():
                raise ValueError("Expected private CLI rejection")
        token = next(iter(sorted(linked)))
        cases = [(s, []), (b, bio + usage), (p, regions + dino + usage),
                 (palette, regions + usage), (trait, regions + bio + usage + ["--record-id", token])]
        # There are no originals or model files in this private source root.
        with patch.object(s.r, "summarize", side_effect=AssertionError("Unexpected image audit")) as audit, \
                patch.object(s.r, "image_info", side_effect=AssertionError("Unexpected format inspection")) as info, \
                patch.object(p, "read_focal", side_effect=AssertionError("Unexpected focal crop")) as focal, \
                patch.object(b, "runtime", side_effect=AssertionError("Unexpected model runtime")) as model:
            for mod, extra in cases:
                blocked(mod, base + extra, parse=True); missing += 1
                blocked(mod, base + hold[:-1] + ["f"*64] + extra); invalid += 1
            for item in sorted(linked):
                try:
                    trait.run(source, "registry16.json", REG, "boxes-rights-hold-registry16.json", BOX,
                              "absent-regions.json", "a"*64, item, "absent-bio.bin", "absent-bio.json",
                              s.r.USAGE, hold_file="rights-hold-registry16.json", hold_pin=HOLD)
                except s.h.NasoFieldError as exc:
                    if "held digital identity" not in str(exc):
                        raise
                else:
                    raise ValueError("Held trait direct API query passed")
                blocked(trait, base + hold + regions + bio + usage + ["--record-id", item]); direct += 1
            audit.assert_not_called(); info.assert_not_called(); focal.assert_not_called(); model.assert_not_called()
        held_sha = {row["sha256"] for row in rows if row["record_id"] in linked}
        original_inspect, original_decode = s.r.image_info, s.v._image
        def inspect(raw):
            if digest(raw) in held_sha: raise AssertionError("Held format inspection")
            return original_inspect(raw)
        def decode(raw):
            if digest(raw) in held_sha: raise AssertionError("Held image decode")
            return original_decode(raw)
        # Actual byte-verified filtered bank and inexpensive, real descriptor CLI.
        # Never decode the withheld identity, including during restoration.
        with patch.object(s.r, "image_info", side_effect=inspect), patch.object(s.v, "_image", side_effect=decode):
            restore.run(source, output, "restore-snapshot.json", MANIFEST, s.r.USAGE)
            valid = base.copy(); valid[1] = str(output)
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                status = s.main(valid + hold)
            if status != 0 or err.getvalue():
                raise ValueError("Filtered retrieval CLI did not complete")
            result = json.loads(out.getvalue())
        if result["rights_hold_manifest_sha256"] != HOLD or result["target_assets"] + result["control_assets"] != 14:
            raise ValueError("Filtered gallery receipt changed")
        return {"schema": "finder-source-photo-comparator-hold-replay-v1", "usage": s.r.USAGE,
                "registry_sha256": REG, "filtered_boxes_sha256": BOX, "holds_sha256": HOLD,
                "registry_records": len(rows), "held_records": len(held), "linked_held_records": len(linked),
                "missing_hold_cli_rejections": missing, "invalid_hold_pin_cli_rejections": invalid,
                "direct_held_trait_cli_rejections": direct, "direct_held_trait_api_rejections": direct, "blocked_path_original_audits": 0,
                "blocked_path_format_inspections": 0, "blocked_path_focal_crops": 0,
                "blocked_path_model_loads": 0, "held_format_inspections": 0, "held_image_decodes": 0,
                "filtered_retrieval_cli_completed": True, "filtered_target_assets": result["target_assets"],
                "filtered_control_assets": result["control_assets"], "filtered_supported_queries": result["supported_queries"],
                "scientific_validation": False, "training_performed": False, "model_eligible": False,
                "independence_certified": False}


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]), Path(sys.argv[2])), sort_keys=True, indent=2))
