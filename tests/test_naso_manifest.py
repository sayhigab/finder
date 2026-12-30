"""Synthetic metadata only: tests of contracts, not scientific model accuracy."""
import csv
import hashlib
import hmac
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit.naso_manifest import FIELDS, audit_naso_manifest, NASO, TARGET_MIN

TARGETS = [219665, 278005, 219668]  # synthetic fixture, NOT pilot selection
KEY = b"not-a-real-private-key-synthetic-fixture"


def token(value):
    return hmac.new(KEY, value.encode(), hashlib.sha256).hexdigest()


def make_row(i, stage="controlled", split="test", kind="target", aphia=219665):
    name = NASO[aphia] if aphia in NASO else "Synthetic fish"
    partition = f"{stage}-{split}"
    return dict(
        asset_id=token(f"asset-{partition}-{kind}-{aphia}-{i}"),
        modality=stage, disposition="included", exclusion_reason="", split=split,
        label_kind=kind, aphia_id=str(aphia) if kind != "nonfish" else "",
        accepted_name=name if kind != "nonfish" else "",
        label_review="verified_double",
        label_evidence_url="https://example.invalid/synthetic-taxon",
        license="CC-BY-4.0", rights_review="verified",
        rights_evidence_url="https://example.invalid/synthetic-license",
        photo_source_url="https://example.invalid/private-photo-identity",
        attribution="Private synthetic attribution",
        capture_group=token(f"capture-{partition}-{kind}-{aphia}-{i}"),
        source_group=token(f"source-{partition}-{i % 2}"),
        photographer_group=token(f"person-{partition}-{i % 5}") if stage == "underwater" else "",
        site_group=token(f"site-{partition}-{i % 2}") if stage == "underwater" else "",
        specimen_condition="not_applicable" if kind == "nonfish" else (
            "live_underwater" if stage == "underwater" else "fresh"),
        life_stage="not_applicable" if kind == "nonfish" else "unknown",
        sex="not_applicable" if kind == "nonfish" else "unknown",
        view_orientation="not_applicable" if kind == "nonfish" else "lateral",
        full_frame_review="pending",
        fish_only_review="pending" if stage == "underwater" and kind != "nonfish" else "not_applicable",
        background_only_review="pending" if stage == "underwater" and kind != "nonfish" else "not_applicable",
    )


class NasoManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.plan = self.root / "plan.json"
        self.manifest = self.root / "private.csv"
        self.plan.write_text(json.dumps({"schema_version": 1, "taxonomy_snapshot": "2026-12-29",
            "planned_date": "2026-12-30", "target_aphia_ids": TARGETS}))

    def tearDown(self):
        self.temp.cleanup()

    def audit(self, rows):
        with self.manifest.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return audit_naso_manifest(self.manifest, self.plan)

    def test_snapshot_has_21_accepted_names_not_selected_targets(self):
        self.assertEqual(len(NASO), 21)
        self.assertNotIn(219669, NASO)  # taxon inquirendum excluded

    def test_empty_or_one_sample_does_not_establish_readiness(self):
        report = self.audit([])
        self.assertEqual(report["metadata_gate"], "blocked")
        self.assertFalse(report["declared_support_ok"])
        report = self.audit([make_row(1)])
        self.assertTrue(report["metadata_contract_ok"])
        self.assertFalse(report["scientific_accuracy_measured"])
        self.assertFalse(report["training_authorized_by_audit"])
        self.assertFalse(report["pixel_review_completed"])

    def test_requires_explicit_license_provenance_and_double_review(self):
        row = make_row(1)
        row.update(license="CC-BY-NC-4.0", label_review="single", rights_evidence_url="")
        report = self.audit([row])
        self.assertEqual(report["metadata_gate"], "blocked")
        self.assertEqual(report["included_valid_rows"], 0)
        self.assertIn("rights_not_explicitly_eligible", report["validation_errors"])
        self.assertIn("label_not_doubly_verified", report["validation_errors"])
        self.assertIn("invalid_rights_evidence_url", report["validation_errors"])

    def test_accepts_exact_legacy_attribution_licenses_not_restrictive_variants(self):
        for license_id in ("CC-BY-1.0", "CC-BY-2.0", "CC-BY-2.5", "CC-BY-3.0",
                           "CC-BY-3.0-AU", "CC-BY-4.0", "CC0-1.0", "PDM-1.0", "PD"):
            with self.subTest(license_id=license_id):
                row = make_row(1)
                row["license"] = license_id
                report = self.audit([row])
                self.assertTrue(report["metadata_contract_ok"])
                self.assertEqual(report["included_valid_rows"], 1)
        for license_id in ("CC-BY-SA-2.0", "CC-BY-NC-2.5", "CC-BY-ND-1.0",
                           "CC-BY-2.5-SA", "CC BY 2.0", "CC-BY"):
            with self.subTest(license_id=license_id):
                row = make_row(1)
                row["license"] = license_id
                report = self.audit([row])
                self.assertIn("rights_not_explicitly_eligible", report["validation_errors"])
                self.assertEqual(report["included_valid_rows"], 0)

    def test_cli_private_malformed_fields_in_report_and_run(self):
        row = make_row(1)
        row.update(asset_id="PRIVATE_ASSET_VALUE", capture_group="PRIVATE_GROUP_VALUE",
                   license="PRIVATE_LICENSE_VALUE", accepted_name="PRIVATE_LABEL_VALUE",
                   photo_source_url="PRIVATE_URL_VALUE", attribution="PRIVATE_ATTRIBUTION_VALUE")
        self.audit([row])
        out = self.root / "malformed-run"
        src = str(Path(__file__).resolve().parents[1]/"src")
        env = dict(os.environ, PYTHONPATH=src)
        subprocess.run([sys.executable,"-m","finder_audit","naso-manifest",
                        "--manifest",str(self.manifest),"--plan",str(self.plan),"--output",str(out)],
                        env=env,cwd=self.root,check=True,capture_output=True)
        report = json.loads((out/"naso_manifest.json").read_text())
        run = json.loads((out/"run.json").read_text())
        self.assertEqual(report["metadata_gate"],"blocked")
        self.assertEqual(run["status"],"FINISHED")
        self.assertIn("asset_id_not_hmac",report["validation_errors"])
        self.assertIn("invalid_capture_group",report["validation_errors"])
        self.assertIn("accepted_name_mismatch",report["validation_errors"])
        combined = json.dumps(report) + json.dumps(run)
        self.assertNotIn("PRIVATE_",combined)
        self.assertNotIn(str(self.root),combined)

    def test_unknown_excluded_not_negative_training_evidence(self):
        row = make_row(1)
        row.update(disposition="excluded", split="", license="", label_review="",
                   exclusion_reason="label_ambiguous_or_unverified")
        report = self.audit([row])
        self.assertTrue(report["metadata_contract_ok"])
        self.assertEqual(report["excluded_valid_rows"], 1)
        row["split"] = "train"
        self.assertIn("excluded_row_assigned_split", self.audit([row])["validation_errors"])

    def test_forbids_unregistered_target_and_training_controls(self):
        a = make_row(1, aphia=219673)
        b = make_row(2, split="train", kind="unseen_congener", aphia=219673)
        c = make_row(3, stage="underwater", split="train")
        result = self.audit([a, b, c])
        for code in ("target_not_preregistered", "heldout_control_in_training", "invalid_stage_split"):
            self.assertIn(code, result["validation_errors"])

    def test_cross_stage_and_cross_split_declarations_and_privacy(self):
        a = make_row(1)
        b = make_row(2, stage="underwater")
        c = make_row(3, split="train")
        b["capture_group"] = a["capture_group"]
        c["source_group"] = a["source_group"]
        report = self.audit([a, b, c])
        self.assertEqual(report["cross_partition_group_counts"]["capture_group"], 1)
        self.assertEqual(report["cross_partition_group_counts"]["source_group"], 1)
        self.assertFalse(report["metadata_contract_ok"])
        serialized = json.dumps(report)
        for value in (a["capture_group"], a["source_group"], a["asset_id"],
                      a["photo_source_url"], a["attribution"]):
            self.assertNotIn(value, serialized)

    def test_underwater_requires_person_and_site_groups(self):
        row = make_row(1, stage="underwater")
        row["photographer_group"] = ""
        row["site_group"] = "raw-location"
        result = self.audit([row])
        self.assertIn("invalid_photographer_group", result["validation_errors"])
        self.assertIn("invalid_site_group", result["validation_errors"])
        self.assertNotIn("raw-location", json.dumps(result))

    def test_conditions_separate_preserved_from_live_and_unknown_is_preserved(self):
        a = make_row(1)
        a["specimen_condition"] = "preserved"
        b = make_row(2, stage="underwater")
        b["specimen_condition"] = "preserved"
        report = self.audit([a,b])
        self.assertIn("invalid_specimen_condition", report["validation_errors"])
        bucket = next(x for x in report["support"] if x["modality"] == "controlled"
                      and x["split"] == "test" and x["label"] == NASO[219665])
        self.assertEqual(bucket["image_counts_by_declared_stratum"]["specimen_condition"], {"preserved":1})
        self.assertEqual(bucket["image_counts_by_declared_stratum"]["life_stage"], {"unknown":1})
        a["view_orientation"] = "oblique"
        self.assertIn("invalid_view_orientation", self.audit([a])["validation_errors"])

    def test_underwater_matched_views_flagged_on_same_original_not_counted_as_samples(self):
        a, b = make_row(1, stage="underwater"), make_row(2, stage="underwater")
        a.update(full_frame_review="verified", fish_only_review="verified", background_only_review="verified")
        b.update(full_frame_review="verified", fish_only_review="verified")
        report = self.audit([a,b])
        self.assertEqual(report["underwater_matched_views"]["eligible_originals"],2)
        self.assertEqual(report["underwater_matched_views"]["declared_complete_review_sets"],1)
        self.assertFalse(report["underwater_matched_views"]["declared_complete_review"])
        self.assertFalse(report["pixel_review_completed"])
        b["background_only_review"] = "not_applicable"
        self.assertIn("invalid_background_only_review", self.audit([a,b])["validation_errors"])

    def test_repeated_assets_and_conflicting_capture_labels(self):
        a, b, c = make_row(1), make_row(2, aphia=278005), make_row(3)
        b["capture_group"] = a["capture_group"]
        c["asset_id"] = a["asset_id"]
        result = self.audit([a,b,c])
        self.assertEqual(result["conflicting_capture_label_groups"], 1)
        self.assertEqual(result["validation_errors"]["repeated_asset_id"], 1)

    def test_support_counts_independent_declared_units_not_frames(self):
        rows = [make_row(i) for i in range(30)]
        for row in rows:
            row["capture_group"] = rows[0]["capture_group"]
        result = self.audit(rows)
        bucket = next(x for x in result["support"] if x["modality"] == "controlled"
                      and x["split"] == "test" and x["label"] == NASO[219665])
        self.assertEqual(bucket["images"], 30)
        self.assertEqual(bucket["distinct_declared_groups"]["capture_group"], 1)
        self.assertFalse(bucket["passes_declared_support"])

    def test_synthetic_perfect_metadata_support_gates_separate_stages(self):
        rows = []
        for (stage, split), minimum in TARGET_MIN.items():
            for target in TARGETS:
                rows.extend(make_row(i, stage, split, aphia=target) for i in range(minimum))
            if split != "train":
                for kind, aphia in (("unseen_congener",219673), ("other_fish",99999), ("nonfish",0)):
                    rows.extend(make_row(i, stage, split, kind, aphia) for i in range(10))
        result = self.audit(rows)
        self.assertEqual(result["metadata_gate"], "ready_for_private_pixel_review")
        self.assertFalse(result["training_authorized_by_audit"])
        self.assertFalse(result["scientific_accuracy_measured"])
        controlled = self.audit([r for r in rows if r["modality"] == "controlled"])
        self.assertEqual(controlled["stage_gates"]["controlled"], "ready_for_private_pixel_review")
        self.assertEqual(controlled["stage_gates"]["underwater"], "blocked")

    def test_invalid_plan_no_partial_target_list(self):
        self.plan.write_text(json.dumps({"schema_version": 1, "taxonomy_snapshot": "2026-12-29",
            "planned_date": "2026-12-30", "target_aphia_ids": [219665,219665,219669]}))
        with self.assertRaisesRegex(ValueError,"distinct accepted"):
            self.audit([])

    def test_cli_report_provenance_and_no_private_values(self):
        row = make_row(1)
        self.audit([row])
        out = self.root / "run"
        src = str(Path(__file__).resolve().parents[1]/"src")
        env = dict(os.environ, PYTHONPATH=src)
        cmd = [sys.executable, "-m", "finder_audit", "naso-manifest",
               "--manifest",str(self.manifest),"--plan",str(self.plan),"--output",str(out)]
        subprocess.run(cmd, env=env, cwd=self.root, check=True, capture_output=True)
        report = (out/"naso_manifest.json").read_text()
        run = (out/"run.json").read_text()
        self.assertIn("blocked", report)
        self.assertIn("naso_manifest.json", json.loads(run)["artifacts"])
        for value in (row["asset_id"], row["photo_source_url"], row["attribution"], str(self.root)):
            self.assertNotIn(value, report + run)


if __name__ == "__main__":
    unittest.main()
