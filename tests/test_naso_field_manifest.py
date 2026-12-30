"""Synthetic field-only gate tests: no visual examples or scientific results."""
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

from finder_audit.naso_field_manifest import (
    CANDIDATES, ELEGANS, FIELD_FIELDS, LITURATUS, TARGET_MIN, PROTOCOL,
    audit_naso_field_manifest,
)
from finder_audit.naso_manifest import NASO, SNAPSHOT, _validate

KEY = b"synthetic-field-only-test-not-a-real-key"
TARGETS = sorted(CANDIDATES)  # synthetic fixture, not a real class lock


def token(value):
    return hmac.new(KEY,value.encode(),hashlib.sha256).hexdigest()


def make_row(i, split="test", kind="target", aphia=LITURATUS):
    part = f"field-{split}"
    # Five connected synthetic components; each shares an audited fake site and
    # coorte among classes, without crossing actual splits.
    cluster = i % 5
    name = NASO.get(aphia, "Synthetic fish")
    return {
        "asset_id":token(f"asset-{part}-{kind}-{aphia}-{i}"),
        "modality":"underwater","disposition":"included","exclusion_reason":"","split":split,
        "label_kind":kind,"aphia_id":str(aphia) if kind!="nonfish" else "",
        "accepted_name":name if kind!="nonfish" else "",
        "label_review":"verified_double","label_evidence_url":"https://example.invalid/PRIVATE_LABEL_EVIDENCE",
        "license":"CC-BY-4.0","rights_review":"verified",
        "rights_evidence_url":"https://example.invalid/PRIVATE_RIGHTS_DATA",
        "photo_source_url":"https://example.invalid/PRIVATE_PHOTO_SOURCE","attribution":"PRIVATE_ATTRIBUTION",
        "capture_group":token(f"capture-{part}-{kind}-{aphia}-{i}"),
        "source_group":token(f"source-{part}-{cluster}"),
        "photographer_group":token(f"photographer-{part}-{cluster}"),
        "site_group":token(f"site-{part}-{cluster}"),
        "duplicate_group":token(f"duplicate-{part}-{kind}-{aphia}-{i}"),
        "specimen_condition":"not_applicable" if kind=="nonfish" else "live_underwater",
        "life_stage":"not_applicable" if kind=="nonfish" else "unknown",
        "sex":"not_applicable" if kind=="nonfish" else "unknown",
        "view_orientation":"not_applicable" if kind=="nonfish" else "lateral",
        "full_frame_review":"pending",
        "fish_only_review":"not_applicable" if kind=="nonfish" else "pending",
        "background_only_review":"not_applicable" if kind=="nonfish" else "pending",
    }


def supported_rows(targets=TARGETS):
    rows = []
    for split, count in TARGET_MIN.items():
        for aphia in targets:
            rows.extend(make_row(i,split,aphia=aphia) for i in range(count))
        if split != "train":
            for kind, aphia in (("unseen_congener",ELEGANS),("unseen_congener",219664),
                                ("other_fish",99999),("nonfish",0)):
                rows.extend(make_row(i,split,kind,aphia) for i in range(10))
    return rows


class NasoFieldManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root/"PRIVATE_FIELD.csv"
        self.plan = self.root/"PRIVATE_PLAN.json"
        self.rationale = self.root/"PRIVATE_RATIONALE.json"
        self.write_plan(TARGETS)

    def tearDown(self):
        self.temp.cleanup()

    def write_plan(self, ids, rationale=None):
        if rationale is None:
            rationale = {
                "selection_basis":{"categories":["metadata","biological","rights"],"detail":"PRIVATE_SELECTION_DETAIL"},
                "omissions":{str(i):{"categories":["metadata"],"reason":"PRIVATE_OMISSION_DETAIL"}
                             for i in CANDIDATES-set(ids)},
            }
        self.rationale.write_text(json.dumps(rationale),encoding="utf-8")
        self.plan.write_text(json.dumps({"schema_version":1,"protocol":PROTOCOL,"taxonomy_snapshot":SNAPSHOT,
            "planned_date":"2026-12-30","target_aphia_ids":ids,
            "rationale_sha256":hashlib.sha256(self.rationale.read_bytes()).hexdigest()}),encoding="utf-8")

    def audit(self,rows):
        with self.manifest.open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=FIELD_FIELDS)
            writer.writeheader();writer.writerows(rows)
        return audit_naso_field_manifest(self.manifest,self.plan,self.rationale)

    def test_different_protocol_and_thresholds_no_scientific_claim(self):
        result=self.audit(supported_rows())
        self.assertEqual(result["protocol"],PROTOCOL)
        self.assertEqual(result["metadata_gate"],"ready_for_private_pixel_review")
        self.assertTrue(result["declared_support_ok"])
        self.assertFalse(result["controlled_transfer_validated"])
        self.assertFalse(result["scientific_accuracy_measured"])
        self.assertFalse(result["training_authorized_by_audit"])
        self.assertFalse(result["cross_stage_pixel_independence_verified"])
        self.assertFalse(result["anatomy_robustness_validated"])
        self.assertEqual(len(result["support"]),20) # 4 targets * 3 + four control strata * 2
        for cell in result["support"]:
            self.assertGreaterEqual(cell["declared_connected_components"],5)
            self.assertTrue(cell["passes_declared_support"])

    def test_targets_restricted_to_candidate_list_and_private_rationale(self):
        self.write_plan([219671,219665,219668])
        result=self.audit([])
        self.assertEqual(result["omitted_provisional_candidates"],1)
        self.assertNotIn("PRIVATE_",json.dumps(result))
        self.write_plan([219671,219665,ELEGANS])
        with self.assertRaisesRegex(ValueError,"provisional candidate"):
            self.audit([])
        self.write_plan([219671,219665,219668],{"selection_basis":{"categories":["metadata"],"detail":"reason"},"omissions":{}})
        with self.assertRaisesRegex(ValueError,"every omitted"):
            self.audit([])
        self.write_plan(TARGETS,{"selection_basis":{"categories":["model_outcome"],"detail":"PRIVATE_SCORE"},"omissions":{}})
        with self.assertRaisesRegex(ValueError,"permitted evidence basis"):
            self.audit([])
        self.write_plan(TARGETS)
        self.rationale.write_text("changed private rationale",encoding="utf-8")
        with self.assertRaisesRegex(ValueError,"registered digest"):
            self.audit([])

    def test_control_train_and_controlled_photos_blocked(self):
        a=make_row(1,split="train",kind="unseen_congener",aphia=ELEGANS)
        b=make_row(2);b.update(modality="controlled",specimen_condition="fresh",
                                fish_only_review="not_applicable",background_only_review="not_applicable")
        c=make_row(3,split="train",kind="unseen_congener",aphia=219664)
        result=self.audit([a,b,c])
        self.assertEqual(result["metadata_gate"],"blocked")
        self.assertEqual(result["validation_errors"]["heldout_control_in_training"],2)
        self.assertIn("field_only_modality_required",result["validation_errors"])

    def test_reuses_rights_label_checks_and_exclusions(self):
        a=make_row(1);a["license"]="CC-BY-SA-4.0";a["label_review"]="single"
        b=make_row(2);b.update(disposition="excluded",split="",license="",
                           exclusion_reason="label_ambiguous_or_unverified")
        result=self.audit([a,b])
        self.assertEqual(result["included_valid_rows"],0)
        self.assertEqual(result["excluded_valid_rows"],1)
        self.assertIn("rights_not_explicitly_eligible",result["validation_errors"])
        self.assertIn("label_not_doubly_verified",result["validation_errors"])

    def test_bridge_exclusion_reason_is_field_only_and_aggregated(self):
        a=make_row(1)
        a.update(disposition="excluded",split="",exclusion_reason="group_bridge_conflict")
        result=self.audit([a])
        self.assertEqual(result["excluded_valid_rows"],1)
        self.assertEqual(result["exclusion_counts"],{"group_bridge_conflict":1})
        self.assertEqual(result["included_valid_rows"],0)
        self.assertIn("invalid_exclusion_reason",_validate(a,frozenset(TARGETS)))
        a["split"]="train"
        self.assertIn("excluded_row_assigned_split",self.audit([a])["validation_errors"])

    def test_transitive_group_graph_and_overlaps(self):
        a,b,c = make_row(1,"train"),make_row(2,"validation"),make_row(3,"test")
        b["photographer_group"]=a["photographer_group"]
        c["site_group"]=b["site_group"]
        result=self.audit([a,b,c])
        self.assertEqual(result["declared_group_graph"]["connected_components"],1)
        self.assertEqual(result["declared_group_graph"]["cross_partition_components"],1)
        self.assertEqual(result["declared_group_graph"]["cross_partition_group_counts"]["site_group"],1)
        self.assertEqual(result["declared_group_graph"]["cross_partition_group_counts"]["photographer_group"],1)
        self.assertFalse(result["metadata_contract_ok"])

    def test_duplicate_group_cannot_inflate_capture_support(self):
        a,b=make_row(1),make_row(2)
        b["duplicate_group"]=a["duplicate_group"]
        result=self.audit([a,b])
        self.assertEqual(result["duplicate_groups_with_multiple_capture_ids"],1)
        self.assertFalse(result["metadata_contract_ok"])
        b["capture_group"]=a["capture_group"]
        result=self.audit([a,b])
        self.assertEqual(result["duplicate_groups_with_multiple_capture_ids"],0)
        self.assertTrue(result["metadata_contract_ok"])
        cell=next(c for c in result["support"] if c["split"]=="test" and c["label"]==NASO[LITURATUS])
        self.assertEqual(cell["images"],2)
        self.assertEqual(cell["distinct_declared_groups"]["capture_group"],1)

    def test_components_floor_prevents_frames_as_independent_units(self):
        rows = [make_row(i) for i in range(20)]
        # One source links five otherwise different photographers/sites into one.
        for r in rows: r["source_group"]=rows[0]["source_group"]
        # Two source groups, but one site links them (and all five photographers).
        rows[1]["source_group"]=token("another-source")
        for r in rows: r["site_group"]=rows[0]["site_group"]
        rows[1]["site_group"]=token("another-site")
        result=self.audit(rows)
        cell=next(c for c in result["support"] if c["split"]=="test" and c["label"]==NASO[LITURATUS])
        self.assertEqual(cell["distinct_declared_groups"]["capture_group"],20)
        self.assertEqual(cell["distinct_declared_groups"]["photographer_group"],5)
        self.assertEqual(cell["distinct_declared_groups"]["site_group"],2)
        self.assertEqual(cell["distinct_declared_groups"]["source_group"],2)
        self.assertEqual(cell["declared_connected_components"],1)
        self.assertFalse(cell["passes_declared_support"])

    def test_elegans_is_separate_control_shared_sites_not_independence_proof(self):
        rows=supported_rows()
        result=self.audit(rows)
        challenge=result["shared_site_challenges"]["lituratus_elegans"]
        self.assertEqual(challenge["test_shared_sites"],5)
        self.assertEqual(challenge["lituratus_capture_groups_at_shared_sites"],20)
        self.assertEqual(challenge["elegans_capture_groups_at_shared_sites"],10)
        self.assertTrue(challenge["declared_shared_site_support_ok"])
        self.assertFalse(challenge["anatomy_robustness_validated"])
        self.assertIn("Naso brachycentron", {c["accepted_name"] for c in result["other_unseen_congener_support_by_taxon"]})
        for r in rows:
            if r["split"]=="test" and r["aphia_id"]==str(ELEGANS):
                r["site_group"]=token("elegans-separated-"+r["site_group"])
        result=self.audit(rows)
        self.assertEqual(result["metadata_gate"],"ready_for_private_pixel_review")
        challenge=result["shared_site_challenges"]["lituratus_elegans"]
        self.assertEqual(challenge["test_shared_sites"],0)
        self.assertEqual(challenge["challenge_status"],"unverified_missing_shared_site_support")
        self.assertFalse(challenge["anatomy_robustness_validated"])

    def test_missing_elegans_cannot_be_replaced_by_more_other_controls(self):
        rows=[r for r in supported_rows() if r["aphia_id"]!=str(ELEGANS)]
        result=self.audit(rows)
        self.assertEqual(result["metadata_gate"],"blocked")
        cells=[c for c in result["support"] if c["label"]=="unseen_elegans"]
        self.assertEqual(len(cells),2)
        self.assertTrue(all(not c["passes_declared_support"] for c in cells))

    def test_lituratus_omitted_challenge_still_unverified(self):
        targets = sorted(CANDIDATES-{LITURATUS})
        self.write_plan(targets)
        result=self.audit(supported_rows(targets))
        self.assertEqual(result["metadata_gate"],"ready_for_private_pixel_review")
        self.assertEqual(result["shared_site_challenges"]["lituratus_elegans"]["challenge_status"],
                         "unverified_lituratus_not_selected")
        self.assertFalse(result["anatomy_robustness_validated"])

    def test_cli_hashes_only_private_inputs_and_invalid_values_not_leaked(self):
        row=make_row(1)
        row["duplicate_group"]="PRIVATE_MALFORMED_TOKEN"
        self.audit([row])
        src=str(Path(__file__).resolve().parents[1]/"src")
        out=self.root/"PRIVATE_OUT"
        completed=subprocess.run([sys.executable,"-m","finder_audit","naso-field-manifest",
            "--manifest",str(self.manifest),"--plan",str(self.plan),"--rationale",str(self.rationale),
            "--output",str(out)],env=dict(os.environ,PYTHONPATH=src),cwd=self.root,check=True,capture_output=True,text=True)
        report=(out/"naso_field_manifest.json").read_bytes()
        run=json.loads((out/"run.json").read_text())
        self.assertEqual(run["config"]["rationale_sha256"],hashlib.sha256(self.rationale.read_bytes()).hexdigest())
        self.assertEqual(run["artifacts"]["naso_field_manifest.json"]["sha256"],hashlib.sha256(report).hexdigest())
        self.assertIn("invalid_duplicate_group",json.loads(report)["validation_errors"])
        combined=report.decode()+json.dumps(run)+completed.stdout+completed.stderr
        self.assertNotIn("PRIVATE_",combined)
        self.assertNotIn(str(self.root),combined)
        self.assertNotIn(row["asset_id"],combined)


if __name__=="__main__":
    unittest.main()
