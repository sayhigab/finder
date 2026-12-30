"""Synthetic metadata only; the fixtures do not assert taxonomic or image facts."""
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

from finder_audit.acanthurus_manifest import (
    FIELDS, GROUP_FIELDS, TARGETS, TAXONOMY, TARGET_MIN, audit_acanthurus_manifest,
    _media_identity,
)


def token(value):
    return hmac.new(b"synthetic-not-private-key", value.encode(), hashlib.sha256).hexdigest()


def row(i, modality="controlled", split="test", kind="target", aphia=159578):
    partition = f"{modality}-{split}"
    # Two graph components in every cell; photographer group stays nested in
    # one cohort instead of inadvertently connecting the two cohort sets.
    cohort = i % 2
    person = f"{cohort}-{(i // 2) % 3}"
    unit = f"{partition}-{kind}-{aphia}-{i}"
    nonfish = kind == "nonfish"
    underwater = modality == "underwater"
    return dict(asset_id=token("asset-" + unit), modality=modality, disposition="included",
        exclusion_reason="", split=split, label_kind=kind, aphia_id="" if nonfish else str(aphia),
        accepted_name="" if nonfish else TAXONOMY.get(aphia, "Synthetic fish"),
        label_review="verified_double", label_evidence_url="https://example.invalid/taxon",
        license="CC-BY-4.0", rights_review="verified", rights_evidence_url="https://example.invalid/rights",
        photo_source_url=f"https://example.invalid/photos/{partition}/{cohort}", media_asset_url=f"https://example.invalid/media/{unit}", attribution="synthetic private attribution",
        capture_group=token("capture-" + unit), source_group=token(f"source-{partition}-{cohort}"),
        photographer_group=token(f"photographer-{partition}-{person}"),
        site_group=token(f"site-{partition}-{cohort}"), cohort_group=token(f"cohort-{partition}-{cohort}"),
        duplicate_group=token("duplicate-" + unit), capture_date="2024-01-01" if underwater else "2016-01-01",
        country_code="BR", exposure_status="not_previously_viewed", exposure_origin="none",
        specimen_condition="not_applicable" if nonfish else ("live_underwater" if underwater else "fresh"),
        life_stage="not_applicable" if nonfish else "unknown", sex="not_applicable" if nonfish else "unknown",
        view_orientation="not_applicable" if nonfish else "lateral", full_frame_review="pending",
        fish_only_review="pending" if underwater and not nonfish else "not_applicable",
        background_only_review="pending" if underwater and not nonfish else "not_applicable")


def wave():
    result = []
    for i in range(9):
        r = row(i, "underwater", "wave", "nonfish", 0)
        r.update(disposition="excluded", split="", exclusion_reason="prior_exposure",
                 exposure_status="previously_viewed", exposure_origin="visibility_wave1",
                 capture_date="2023-12-31")
        result.append(r)
    return result


def full_rows():
    rows = wave()
    for (modality, split), minimum in TARGET_MIN.items():
        for target in sorted(TARGETS):
            rows.extend(row(i, modality, split, aphia=target) for i in range(minimum))
        if split != "train":
            rows.extend(row(i, modality, split, "unseen_congener", 301914 if i % 2 else 126750)
                        for i in range(10))
            for kind, aphia in (("other_fish", 99999), ("nonfish", 0)):
                rows.extend(row(i, modality, split, kind, aphia) for i in range(10))
    return rows


class AcanthurusManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.plan = self.root / "plan.json"
        self.manifest = self.root / "private.csv"
        self.plan_data = {"schema_version": 1, "protocol": "acanthurus_br_v1",
                          "taxonomy_snapshot": "2026-12-30", "planned_date": "2026-12-30",
                          "target_aphia_ids": sorted(TARGETS)}
        self.plan.write_text(json.dumps(self.plan_data))

    def tearDown(self):
        self.temp.cleanup()

    def audit(self, rows):
        with self.manifest.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        return audit_acanthurus_manifest(self.manifest, self.plan)

    def test_fixed_target_set(self):
        self.plan_data["target_aphia_ids"] = [159578, 159580, 301914]
        self.plan.write_text(json.dumps(self.plan_data))
        with self.assertRaisesRegex(ValueError, "fixed preregistration"):
            self.audit([])

    def test_empty_incomplete_wave_blocks(self):
        self.assertEqual(self.audit([])["metadata_gate"], "blocked")
        self.assertFalse(self.audit(wave()[:-1])["metadata_contract_ok"])
        report = self.audit(wave())
        self.assertTrue(report["metadata_contract_ok"])
        self.assertFalse(report["prior_exposure"]["private_mapping_verified"])
        self.assertEqual(report["metadata_gate"], "blocked")

    def test_wave_requires_documented_brazilian_historical_underwater_scope(self):
        for field, value in (("modality", "controlled"), ("country_code", "US"),
                             ("capture_date", "2024-01-01"), ("capture_date", "")):
            with self.subTest(field=field, value=value):
                records = wave()
                records[0][field] = value
                result = self.audit(records)
                self.assertIn("known_wave_scope_mismatch", result["validation_errors"])
                self.assertFalse(result["prior_exposure"]["known_wave_count_complete"])
                self.assertEqual(result["metadata_gate"], "blocked")

    def test_full_synthetic_support_and_stage_sequence(self):
        rows = full_rows()
        self.assertEqual(len(rows), 309)
        report = self.audit(rows)
        self.assertEqual(report["metadata_gate"], "ready_for_private_pixel_review")
        self.assertEqual(report["included_valid_rows"], 300)
        for f in ("pixel_review_completed", "training_authorized_by_audit",
                  "scientific_accuracy_measured", "controlled_transfer_validated",
                  "cross_stage_pixel_independence_verified", "congener_contrast_verified"):
            self.assertFalse(report[f])
        self.assertEqual(report["exclusion_counts"], {"prior_exposure": 9})
        field = self.audit([r for r in rows if r["modality"] == "underwater"])
        self.assertEqual(field["stage_gates"]["underwater"], "blocked")
        controlled = self.audit([r for r in rows if r["modality"] == "controlled" or r["disposition"] == "excluded"])
        self.assertEqual(controlled["stage_gates"]["controlled"], "ready_for_private_pixel_review")
        self.assertEqual(controlled["stage_gates"]["underwater"], "blocked")

    def test_country_and_date_scopes(self):
        a = row(1, "underwater")
        a.update(country_code="US", capture_date="2023-12-31")
        b = row(2, "underwater", kind="unseen_congener", aphia=301914)
        b["country_code"] = "US"
        c = row(3)
        c.update(country_code="AU", specimen_condition="preserved")
        d = row(4, "underwater", kind="nonfish", aphia=0)
        d["country_code"] = "US"
        report = self.audit(wave() + [a,b,c,d])
        self.assertEqual(report["validation_errors"]["brazilian_field_context_required"], 2)
        self.assertEqual(report["validation_errors"]["field_capture_before_cutoff"], 1)
        self.assertEqual(report["included_valid_rows"], 2)
        self.assertEqual(next(x for x in report["unseen_congener_support_by_taxon"]
                             if x["accepted_name"] == "Acanthurus tractus" and x["modality"] == "underwater")["non_brazilian_capture_groups"], 1)
        self.assertEqual(next(x for x in report["support"] if x["label"] == "Acanthurus bahianus"
                             and x["modality"] == "controlled" and x["split"] == "test")["image_counts_by_declared_stratum"]["specimen_condition"], {"preserved": 1})

    def test_rights_names_hmacs_controls(self):
        a = row(1)
        a.update(license="CC-BY-NC-4.0", label_review="single",
                 accepted_name="PRIVATE_BAD_NAME", cohort_group="", photographer_group="", site_group="")
        b = row(2, split="train", kind="unseen_congener", aphia=301914)
        c = row(3, kind="other_fish", aphia=99999)
        c["accepted_name"] = "acanthurus unknown"
        report = self.audit(wave() + [a,b,c])
        for f in ("rights_not_explicitly_eligible", "label_not_doubly_verified", "accepted_name_mismatch",
                  "invalid_cohort_group", "invalid_photographer_group", "invalid_site_group",
                  "heldout_control_in_training", "invalid_other_fish_label"):
            self.assertIn(f, report["validation_errors"])
        self.assertNotIn("PRIVATE_BAD_NAME", json.dumps(report))

    def test_transitive_exposure_linkage_and_training_exclusion(self):
        known = wave()
        bridge = row(42)
        bridge.update(disposition="excluded", split="", exclusion_reason="other_reviewed")
        bridge["source_group"] = known[0]["source_group"]
        a = row(7, split="test")
        a["cohort_group"] = bridge["cohort_group"]
        b = row(8, split="train")
        b["photographer_group"] = a["photographer_group"]
        c = row(9, split="validation")
        c.update(exposure_status="unknown", exposure_origin="unknown")
        report = self.audit(known + [bridge,a,b,c])
        self.assertEqual(report["included_valid_rows"], 0)
        self.assertEqual(sum(x["rows"] for x in report["prior_exposure"]["linked_risk_included_rows"]), 2)
        self.assertIn("prior_exposure_or_unknown_not_eligible", report["validation_errors"])
        self.assertEqual(report["metadata_gate"], "blocked")

    def test_cohort_transitive_bridge_cross_split(self):
        a = row(1, split="test")
        b = row(2, split="train")
        bridge = row(3)
        bridge.update(disposition="excluded", split="", exclusion_reason="other_reviewed")
        bridge["cohort_group"] = a["cohort_group"]
        bridge["site_group"] = b["site_group"]
        result = self.audit(wave() + [a,b,bridge])
        self.assertGreater(result["declared_group_graph"]["cross_partition_components"], 0)
        self.assertFalse(result["metadata_contract_ok"])

    def test_shared_source_locator_cannot_inflate_sources(self):
        rows = [row(i) for i in range(20)]
        # Same collection page, conflicting source HMAC declarations, while all
        # other group tokens and capture IDs remain independently shaped.
        for record in rows:
            record["photo_source_url"] = "https://example.invalid/private-shared-page"
        result = self.audit(wave() + rows)
        cell = next(x for x in result["support"] if x["modality"] == "controlled" and x["split"] == "test" and x["label"] == TAXONOMY[159578])
        self.assertEqual(cell["distinct_declared_groups"]["source_group"], 2)
        self.assertEqual(cell["declared_connected_components"], 1)
        self.assertEqual(result["source_locators_with_multiple_source_groups"], 1)
        self.assertFalse(result["metadata_contract_ok"])
        self.assertNotIn("private-shared-page", json.dumps(result))

    def test_shared_source_locator_bridges_excluded_rows(self):
        a = row(1, split="test")
        b = row(2, split="train")
        bridge = row(3, split="excluded-bridge")
        bridge.update(disposition="excluded", split="", exclusion_reason="other_reviewed",
                      photo_source_url=a["photo_source_url"], source_group="",
                      cohort_group=b["cohort_group"])
        report = self.audit(wave() + [a, b, bridge])
        self.assertEqual(report["source_locators_with_multiple_source_groups"], 0)
        self.assertEqual(report["declared_group_graph"]["cross_partition_components"], 1)
        self.assertFalse(report["metadata_contract_ok"])
        bridge["photo_source_url"] = ""
        self.assertEqual(self.audit(wave() + [a, b, bridge])["declared_group_graph"]["cross_partition_components"], 0)

    def test_source_locator_links_prior_exposure_and_requires_https(self):
        known = wave()
        a = row(1)
        a["photo_source_url"] = known[0]["photo_source_url"]
        report = self.audit(known + [a])
        self.assertEqual(report["included_valid_rows"], 0)
        self.assertEqual(report["prior_exposure"]["linked_risk_included_rows"][0]["rows"], 1)
        known[0]["photo_source_url"] = "http://example.invalid/private"
        report = self.audit(known)
        self.assertIn("invalid_photo_source_url", report["validation_errors"])
        self.assertFalse(report["metadata_contract_ok"])

    def test_media_locator_blocks_reuse_across_pages_and_capture_ids(self):
        records = full_rows()
        a, b = records[9:11]
        self.assertNotEqual(a["photo_source_url"], b["photo_source_url"])
        self.assertNotEqual(a["capture_group"], b["capture_group"])
        b["media_asset_url"] = a["media_asset_url"]
        result = self.audit(records)
        self.assertEqual(result["media_locators_repeated_among_included_rows"], 1)
        self.assertEqual(result["media_locators_with_multiple_capture_groups"], 1)
        self.assertEqual(result["metadata_gate"], "blocked")
        self.assertNotIn(a["media_asset_url"], json.dumps(result))
        out = self.root / "blocked"
        src = str(Path(__file__).resolve().parents[1] / "src")
        proc = subprocess.run([sys.executable, "-m", "finder_audit", "acanthurus-manifest",
                               "--manifest", str(self.manifest), "--plan", str(self.plan),
                               "--output", str(out)], env=dict(os.environ, PYTHONPATH=src),
                              cwd=self.root, check=True, capture_output=True)
        report = (out / "acanthurus_manifest.json").read_text()
        self.assertEqual(json.loads(report)["metadata_gate"], "blocked")
        self.assertNotIn(a["media_asset_url"], report + proc.stdout.decode())
        b["capture_group"] = a["capture_group"]
        self.assertEqual(self.audit(records)["media_locators_repeated_among_included_rows"], 1)

    def test_media_locator_links_excluded_bridges_and_exposure(self):
        known = wave()
        a, b = row(1, split="test"), row(2, split="train")
        bridge = row(3, split="excluded-bridge")
        bridge.update(disposition="excluded", split="", exclusion_reason="other_reviewed",
                      media_asset_url=a["media_asset_url"], source_group="",
                      cohort_group=b["cohort_group"], capture_group="")
        result = self.audit(known + [a,b,bridge])
        self.assertEqual(result["declared_group_graph"]["cross_partition_components"], 1)
        self.assertFalse(result["metadata_contract_ok"])
        bridge["media_asset_url"] = known[0]["media_asset_url"]
        result = self.audit(known + [a,b,bridge])
        self.assertEqual(result["included_valid_rows"], 1)
        self.assertEqual(result["prior_exposure"]["linked_risk_included_rows"][0]["rows"], 1)

    def test_inat_variant_alias_blocks_complete_gate_and_cli_without_leak(self):
        records = full_rows()
        a, b = records[9:11]
        private_id = "98765432101234"  # synthetic, not a retrieved observation or photo
        base = f"https://inaturalist-open-data.s3.amazonaws.com/photos/{private_id}/"
        a["media_asset_url"], b["media_asset_url"] = base + "medium.jpg", base + "original.jpg"
        self.assertNotEqual(a["photo_source_url"], b["photo_source_url"])
        self.assertNotEqual(a["capture_group"], b["capture_group"])
        result = self.audit(records)
        self.assertEqual(result["media_locators_repeated_among_included_rows"], 1)
        self.assertEqual(result["media_locators_with_multiple_capture_groups"], 1)
        self.assertEqual(result["metadata_gate"], "blocked")
        self.assertFalse(result["metadata_contract_ok"])
        out = self.root / "inat-alias-cli"
        src = str(Path(__file__).resolve().parents[1] / "src")
        proc = subprocess.run([sys.executable, "-m", "finder_audit", "acanthurus-manifest",
                               "--manifest", str(self.manifest), "--plan", str(self.plan),
                               "--output", str(out)], env=dict(os.environ, PYTHONPATH=src),
                              cwd=self.root, check=True, capture_output=True)
        report = (out / "acanthurus_manifest.json").read_text()
        self.assertEqual(json.loads(report)["metadata_gate"], "blocked")
        output = report + (out / "run.json").read_text() + proc.stdout.decode() + proc.stderr.decode()
        for private in (private_id, base, a["asset_id"], b["capture_group"], str(self.root)):
            self.assertNotIn(private, output)
        b["capture_group"] = a["capture_group"]
        result = self.audit(records)
        self.assertEqual(result["media_locators_repeated_among_included_rows"], 1)
        self.assertEqual(result["media_locators_with_multiple_capture_groups"], 0)
        self.assertFalse(result["metadata_contract_ok"])

    def test_inat_variants_link_cross_partition_excluded_and_exposure(self):
        host = "https://inaturalist-open-data.s3.amazonaws.com/photos/"
        known = wave()
        a, b = row(1, split="test"), row(2, split="train")
        a["media_asset_url"] = host + "1234567890123/medium.jpg"
        bridge = row(3, split="excluded-bridge")
        bridge.update(disposition="excluded", split="", exclusion_reason="other_reviewed",
                      media_asset_url=host + "1234567890123/thumb.jpeg",
                      source_group="", cohort_group=b["cohort_group"], capture_group="")
        result = self.audit(known + [a, b, bridge])
        self.assertEqual(result["declared_group_graph"]["cross_partition_components"], 1)
        self.assertFalse(result["metadata_contract_ok"])
        # An excluded record with a capture group must also contribute to conflicts.
        bridge["capture_group"] = b["capture_group"]
        self.assertEqual(self.audit(known + [a, b, bridge])[
            "media_locators_with_multiple_capture_groups"], 1)
        # The same graph path must carry risk even with distinct URL suffixes.
        known[0]["media_asset_url"] = host + "2234567890123/square.jpg"
        bridge["media_asset_url"] = host + "2234567890123/original.jpeg"
        bridge["capture_group"] = ""
        result = self.audit(known + [a, b, bridge])
        self.assertEqual(result["included_valid_rows"], 1)
        self.assertEqual(result["prior_exposure"]["linked_risk_included_rows"][0]["rows"], 1)
        self.assertFalse(result["metadata_contract_ok"])
        # Direct cross-partition reuse must be counted as well.
        b["media_asset_url"] = host + "1234567890123/large.jpg"
        result = self.audit(known + [a, b])
        self.assertEqual(result["declared_group_graph"]["cross_partition_group_counts"]["media_asset_url"], 1)
        self.assertEqual(result["declared_group_graph"]["cross_partition_components"], 1)

    def test_inat_identity_only_exact_documented_jpeg_namespace(self):
        host = "https://inaturalist-open-data.s3.amazonaws.com"
        base = host + "/photos/1234567890123/"
        key = _media_identity(base + "medium.jpg")
        for variant in ("original", "large", "medium", "small", "thumb", "square"):
            for ext in ("jpg", "jpeg"):
                with self.subTest(variant=variant, ext=ext):
                    self.assertEqual(_media_identity(base + variant + "." + ext), key)
        merely_distinct = [
            host + "/photos/1234567890124/original.jpg",
            base + "original.jpg?versionId=other",
            base + "original.jpg#fragment",
            base + "original.jpg?",
            base + "original.jpg#",
            base + "ORIGINAL.jpg",
            base + "medium.JPG",
            base + "medium.png",
            base + "custom.jpg",
            base + "medium.jpg/extra",
            host + "/photos/01234567890123/original.jpg",
            host + "/photos/0/original.jpg",
            host + "/photos/+1234567890123/original.jpg",
            host + "/photos/%31234567890123/original.jpg",
            host + "/photos/١٢٣/original.jpg",
            host + "/photos//1234567890123/original.jpg",
            host + "/photos/1234567890123/../original.jpg",
            host + ":443/photos/1234567890123/original.jpg",
            host + ".evil.invalid/photos/1234567890123/original.jpg",
            "https://evil.invalid/" + base + "original.jpg",
            "https://static.inaturalist.org/photos/1234567890123/original.jpg",
            "https://www.inaturalist.org/observations/1234567890123",
            "https://www.inaturalist.org/photos/1234567890123",
            "https://s3.amazonaws.com/inaturalist-open-data/photos/1234567890123/original.jpg",
            "https://INATURALIST-OPEN-DATA.s3.amazonaws.com/photos/1234567890123/original.jpg",
            "https://inaturalist-open-data.s3.amazonaws.com@evil.invalid/photos/1234567890123/original.jpg",
        ]
        for candidate in merely_distinct:
            with self.subTest(candidate=candidate):
                self.assertNotEqual(_media_identity(candidate), key)
        # The first has a different valid photo ID, all other URLs remain literal.
        for candidate in merely_distinct[1:]:
            self.assertEqual(_media_identity(candidate), candidate)
        self.assertEqual(_media_identity(""), "")
        a, b = row(1), row(2)
        a["media_asset_url"], b["media_asset_url"] = base + "medium.jpg", base + "original.jpg?versionId=other"
        result = self.audit(wave() + [a, b])
        self.assertEqual(result["media_locators_repeated_among_included_rows"], 0)
        self.assertEqual(result["media_locators_with_multiple_capture_groups"], 0)
        # Literal equality remains protected even outside the alias namespace.
        a["media_asset_url"] = b["media_asset_url"]
        result = self.audit(wave() + [a, b])
        self.assertEqual(result["media_locators_repeated_among_included_rows"], 1)
        self.assertEqual(result["media_locators_with_multiple_capture_groups"], 1)

    def test_media_locator_migration_is_fail_closed(self):
        records = full_rows()
        old_fields = [f for f in FIELDS if f != "media_asset_url"]
        with self.manifest.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=old_fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
        with self.assertRaisesRegex(ValueError, "schema v2"):
            audit_acanthurus_manifest(self.manifest, self.plan)
        records[0]["media_asset_url"] = ""
        records[9]["media_asset_url"] = "http://example.invalid/media/a"
        result = self.audit(records)
        self.assertEqual(result["validation_errors"]["invalid_media_asset_url"], 2)
        self.assertFalse(result["metadata_contract_ok"])

    def test_counts_capture_groups_and_connected_cohorts(self):
        rows = [row(i) for i in range(20)]
        for r in rows:
            r["site_group"] = rows[0]["site_group"]  # combines two otherwise distinct cohorts
        result = self.audit(wave() + rows)
        cell = next(x for x in result["support"] if x["modality"] == "controlled" and x["split"] == "test" and x["label"] == TAXONOMY[159578])
        self.assertEqual(cell["distinct_declared_groups"]["capture_group"], 20)
        self.assertEqual(cell["distinct_declared_groups"]["cohort_group"], 2)
        self.assertEqual(cell["declared_connected_components"], 1)
        self.assertFalse(cell["passes_declared_support"])
        rows[1]["duplicate_group"] = rows[0]["duplicate_group"]
        self.assertEqual(self.audit(wave() + rows)["duplicate_groups_with_multiple_capture_ids"], 1)

    def test_unknown_exposure_requires_linkage_and_duplicates_are_separate(self):
        a = row(1)
        a.update(disposition="excluded", split="", exclusion_reason="exposure_unknown",
                 exposure_status="unknown", exposure_origin="unknown", cohort_group="")
        b = row(2)
        b["duplicate_group"] = ""
        c = row(3)
        c["capture_date"] = "9999-01-01"
        result = self.audit(wave() + [a,b,c])
        for code in ("invalid_cohort_group", "invalid_duplicate_group", "capture_date_in_future"):
            self.assertIn(code, result["validation_errors"])
        self.assertFalse(result["metadata_contract_ok"])

    def test_aggregate_privacy_and_cli(self):
        a = row(1)
        self.audit(wave() + [a])
        out = self.root / "run"
        src = str(Path(__file__).resolve().parents[1] / "src")
        proc = subprocess.run([sys.executable,"-m","finder_audit","acanthurus-manifest",
                              "--manifest",str(self.manifest),"--plan",str(self.plan),"--output",str(out)],
                              env=dict(os.environ, PYTHONPATH=src), cwd=self.root, check=True, capture_output=True)
        report = (out / "acanthurus_manifest.json").read_text()
        run = (out / "run.json").read_text()
        self.assertIn("acanthurus_manifest.json", json.loads(run)["artifacts"])
        for value in (a["asset_id"], a["attribution"], a["photo_source_url"], a["media_asset_url"], str(self.root),
                      *[a[k] for k in GROUP_FIELDS]):
            self.assertNotIn(value, report + run + proc.stdout.decode())
