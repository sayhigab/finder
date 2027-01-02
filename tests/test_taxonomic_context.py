"""Synthetic documentary lookup fixtures; no photos or scientific evaluation."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit import taxonomic_context as context
from finder_audit.taxonomic_reconcile import SPECIES_LEDGER_AUTHORITY, _ledger_citation


def mapping(report, name="Example alpha", source_id=10, target=10, status="accepted"):
    return {"report": report, "name_in_source": name, "aphia_id_in_source": source_id,
            "accepted_name": "Example alpha" if target == 10 else "Example beta",
            "accepted_aphia_id": target, "status": status,
            "name_source": f"https://www.marinespecies.org/rest/AphiaRecordByAphiaID/{source_id}",
            "source": f"https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/{target}"}


def fact(character_id="body_depth", name="Example alpha", **updates):
    row = {"schema_version": "1.0", "taxon": name, "taxon_source": "Name from specimen source",
           "character_id": character_id, "label_pt": "Synthetic", "unit": "percent_SL",
           "observation": "calibrated_lateral", "scope": "Sample A, n=2",
           "evidence_kind": "observed_sample",
           "source": {"url": "https://example.invalid/source", "locator": "Table 1",
                      "license": "CC BY 4.0", "attribution": "Example authors"},
           "status": "literature_not_model_validated", "operator": "interval", "min": 10, "max": 20}
    row.update(updates)
    return row


class ContextTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.knowledge = self.root / "knowledge"
        self.knowledge.mkdir()
        self.ledger = self.root / "taxonomy.json"
        self.payload = {
            "schema_version": "1.0", "retrieved_on": "2026-12-27",
            "authority": SPECIES_LEDGER_AUTHORITY,
            "citation": _ledger_citation("2026-12-27"),
            "nodes_by_aphia_id": {"10": {"rank": "species", "name": "Example alpha"},
                                  "11": {"rank": "species", "name": "Example beta"},
                                  "12": {"rank": "genus", "name": "Example"}},
            "species_mappings": [mapping("KEY-1"), mapping("KEY-2"),
                                 mapping("KEY-1", "Old alpha", 99, 10, "historical_combination"),
                                 mapping("KEY-1", "Example beta", 11, 11)],
        }
        self.pin()

    def pin(self):
        self.ledger.write_text(json.dumps(self.payload), encoding="utf-8")
        self.digest = hashlib.sha256(self.ledger.read_bytes()).hexdigest()

    def write(self, name, *rows):
        path = self.knowledge / name
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def query(self, **kwargs):
        return context.query(self.knowledge, self.ledger, self.digest, 10, **kwargs)

    def test_exact_identity_scope_pagination_and_untouched_values(self):
        first = fact()
        second = fact(scope="Independent Sample B", min=18, max=31)
        self.write("KEY-2-data.jsonl", second)
        self.write("KEY-1-data.jsonl", first, fact(name="Example beta"),
                   fact(name="Example alphabeta"), fact(name="Old alpha"))
        page = self.query(limit=1)
        self.assertEqual(page["pagination"]["total_matches"], 2)
        self.assertEqual(page["pagination"]["next_offset"], 1)
        self.assertEqual(page["records"][0]["fact"], first)
        self.assertNotIn("inference_eligible", page["records"][0]["fact"])
        self.assertEqual(page["excluded"]["identity_not_exact"], 1)
        following = self.query(limit=1, offset=1)
        self.assertEqual(following["records"][0]["fact"], second)
        self.assertIsNone(following["pagination"]["next_offset"])
        self.assertEqual(page["corpus"], following["corpus"])
        self.assertEqual(self.query(offset=20)["records"], [])
        self.assertTrue(page["documentary_only"])
        self.assertFalse(page["scientific_validation"])

    def test_batch_matches_separate_pages_and_reads_once(self):
        self.payload["species_mappings"].extend([
            mapping("KEY-1", "Shared old", 98, 10, "historical_combination"),
            mapping("KEY-1", "Shared old", 99, 11, "historical_combination"),
        ])
        self.pin()
        self.write("KEY-1-data.jsonl", fact(), fact(name="Example beta"),
                   fact(name="Shared old"), fact(inference_eligible=False))
        self.write("KEY-2-data.jsonl", fact(scope="Second source"), fact(character_id="other"))
        kwargs = dict(character_id="body_depth", modality="calibrated_lateral", limit=1)
        for offset in (0, 1, 5):
            expected = {target: context.query(self.knowledge, self.ledger, self.digest, target,
                                               offset=offset, **kwargs) for target in (10, 11)}
            with patch.object(context, "_load", wraps=context._load) as load, \
                 patch.object(context, "_files", wraps=context._files) as files:
                actual = context.query_many(self.knowledge, self.ledger, self.digest, [10, 11],
                                            offset=offset, **kwargs)
            self.assertEqual(load.call_count, 1)
            self.assertEqual(files.call_count, 1)
            self.assertEqual(actual, expected)
            self.assertEqual(actual[10]["excluded"]["identity_not_exact"], 1)
            self.assertEqual(actual[11]["excluded"]["identity_not_exact"], 1)
            self.assertEqual(actual[10]["excluded"]["explicitly_ineligible"], 1)
            self.assertEqual(actual[11]["excluded"]["explicitly_ineligible"], 0)
            self.assertEqual(actual[10]["pagination"]["total_matches"], 2)
            self.assertEqual(actual[11]["pagination"]["total_matches"], 1)
            self.assertEqual(actual[10]["corpus"], actual[11]["corpus"])

    def test_batch_rejects_invalid_any_target_and_limits(self):
        self.write("KEY-1-data.jsonl", fact())
        for targets in ([], [10, 10], [10, 12], [10, 99], [10, True],
                        "10", None, list(range(10, 19))):
            with self.subTest(targets=targets):
                with self.assertRaises(ValueError):
                    context.query_many(self.knowledge, self.ledger, self.digest, targets)
        with self.assertRaises(ValueError):
            context.query_many(self.knowledge, self.ledger, "f"*64, [10, 11])

    def test_batch_preserves_no_follow_and_fails_all_on_invalid_target_fact(self):
        self.write("KEY-1-data.jsonl", fact(), fact(name="Example beta", operator="bad"))
        self.assertEqual(self.query()["pagination"]["total_matches"], 1)
        with self.assertRaises(ValueError):
            context.query_many(self.knowledge, self.ledger, self.digest, [10, 11])
        self.write("KEY-1-data.jsonl", fact())
        (self.knowledge/"KEY-2-link.jsonl").symlink_to(self.knowledge/"KEY-1-data.jsonl")
        with self.assertRaises(ValueError):
            context.query_many(self.knowledge, self.ledger, self.digest, [10, 11])

    def test_filters_and_exclusions_are_exact_and_disjoint(self):
        sa = copy.deepcopy(fact())
        sa["source"]["license"] = "CC BY-SA 4.0"
        nc = copy.deepcopy(fact())
        nc["source"]["license"] = "CC BY-NC 4.0"
        self.write("KEY-1-data.jsonl", fact(), fact(inference_eligible=False),
                   fact(character_id="body_depth_extra"), fact(observation="lateral"),
                   fact(rank="family"), fact(taxon_rank_claim="unresolved_affinity"),
                   sa, nc)
        self.write("KEY-10-data.jsonl", fact())  # no report 10, never match KEY-1
        result = self.query(character_id="body_depth", modality="calibrated_lateral")
        self.assertEqual(result["pagination"]["total_matches"], 1)
        self.assertEqual(result["excluded"], {"explicitly_ineligible": 1,
                         "identity_not_exact": 1, "rank_or_scope_unresolved": 2,
                         "license_not_supported": 2})

    def test_supplement_and_missing_mapping_blocked(self):
        self.write("SUP-X.jsonl", fact())
        self.assertEqual(self.query()["excluded"]["identity_not_exact"], 1)
        self.payload["species_mappings"].append(mapping("SUP-X"))
        self.pin()
        self.assertEqual(self.query()["pagination"]["total_matches"], 1)
        self.payload["species_mappings"].append(mapping("SUP-X", status="historical_combination"))
        self.pin()
        self.assertEqual(self.query()["excluded"]["identity_not_exact"], 1)

    def test_sibling_files_not_read_and_symlink_rejected(self):
        self.write("KEY-1-data.jsonl", fact())
        for name in ("historical", "rank-evidence", "knowledge-cc-by-sa"):
            sibling = self.root / name
            sibling.mkdir()
            (sibling / "KEY-1-data.jsonl").write_text("not JSON", encoding="utf-8")
        self.assertEqual(self.query()["corpus"]["files_scanned"], 1)
        (self.knowledge / "KEY-2-link.jsonl").symlink_to(self.root / "historical" / "KEY-1-data.jsonl")
        with self.assertRaises(ValueError):
            self.query()
        with self.assertRaises(ValueError):
            context.query(self.root / "historical", self.ledger, self.digest, 10)

    def test_invalid_pins_ids_and_page_bounds(self):
        self.write("KEY-1-data.jsonl", fact())
        for target in (12, 99, True):
            with self.assertRaises(ValueError):
                context.query(self.knowledge, self.ledger, self.digest, target)
        with self.assertRaises(ValueError):
            context.query(self.knowledge, self.ledger, "f" * 64, 10)
        for kwargs in ({"limit": 0}, {"limit": 201}, {"offset": -1}, {"modality": "photo"}):
            with self.assertRaises(ValueError):
                self.query(**kwargs)

    def test_wrong_authority_or_mapping_provenance_is_blocked_even_when_repinned(self):
        self.write("KEY-1-data.jsonl", fact())
        original = copy.deepcopy(self.payload)
        for field, value in (
            ("authority", SPECIES_LEDGER_AUTHORITY + "; CAS"),
            ("authority", "Catalog of Fishes plus World Register of Marine Species (WoRMS)"),
            ("citation", _ledger_citation("2026-12-28")),
            ("citation", _ledger_citation("2026-12-27").replace("marinespecies.org", "example.invalid")),
            ("retrieved_on", "2026-12-28"),
        ):
            with self.subTest(field=field, value=value):
                self.payload = copy.deepcopy(original)
                self.payload[field] = value
                self.pin()
                with self.assertRaises(ValueError):
                    self.query()
        for field, value in (
            ("name_source", "https://example.invalid/rest/AphiaRecordByAphiaID/10"),
            ("name_source", "https://www.marinespecies.org/rest/AphiaRecordByAphiaID/11"),
            ("name_source", "https://www.marinespecies.org/foreign/10"),
            ("source", "https://www.marinespecies.org.example.invalid/rest/AphiaClassificationByAphiaID/10"),
            ("source", "https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/11"),
            ("source", "https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/10?foreign=true"),
            ("accepted_name", "Example gamma"),
            ("aphia_id_in_source", 11),
        ):
            with self.subTest(field=field, value=value):
                self.payload = copy.deepcopy(original)
                self.payload["species_mappings"][0][field] = value
                self.pin()
                with self.assertRaises(ValueError):
                    self.query()
        self.payload = copy.deepcopy(original)
        self.payload["species_mappings"][2]["name_source"] = "https://example.invalid/alias"
        self.pin()
        with self.assertRaises(ValueError):
            self.query()

    def test_restrictive_license_declarations_not_promoted(self):
        denied = [
            "CC BY-NC 4.0", "CC BY–ND 4.0", "CC-BY-SA-4.0",
            "CC BYNCND4.0", "CC BY NC SA", "CC BY 4.0; CC-BY-ND 3.0",
            "Public Domain; CC BY-SA 4.0", "CC BY (NonCommercial)",
            "CC BY 4.0; No Derivatives", "CC BY (ShareAlike)",
            "CC BY 4.0; https://creativecommons.org/licenses/by-nc/4.0/",
        ]
        for license in denied:
            with self.subTest(license=license):
                self.assertFalse(context._license_allowed(license))
        for license in ("CC BY 4.0", "CC-BY-3.0-AU", "CC0-1.0", "Public Domain",
                        "CC BY 3.0 AU (texto; imagens excluídas)"):
            self.assertTrue(context._license_allowed(license))

    def test_malformed_fact_fails_closed_and_module_cli_is_path_free(self):
        self.write("KEY-1-data.jsonl", fact(source={}))
        with self.assertRaises(ValueError):
            self.query()
        cmd = [sys.executable, "-m", "finder_audit.taxonomic_context", "--knowledge",
               str(self.knowledge), "--species-ledger", str(self.ledger), "--ledger-sha256",
               self.digest, "--accepted-aphia-id", "10"]
        failed = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 2)
        self.assertNotIn(str(self.root), failed.stderr)
        self.assertEqual(failed.stdout, "")
        self.write("KEY-1-data.jsonl", fact())
        good = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(good.stdout)["pagination"]["total_matches"], 1)
        integrated = subprocess.run([sys.executable, "-m", "finder_audit.cli",
                                     "taxonomic-context", *cmd[3:]],
                                    capture_output=True, text=True)
        self.assertEqual(integrated.returncode, 0, integrated.stderr)
        self.assertEqual(json.loads(integrated.stdout), json.loads(good.stdout))


if __name__ == "__main__":
    unittest.main()
