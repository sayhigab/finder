import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit import api_photo_intake as a
from finder_audit import naso_field_head as h


TAX = {"name": "Examplea testus", "gbif_species_key": 12, "inat_taxon_id": 345}
ROOT = Path(__file__).resolve().parents[1]


def pair(oid=101, pid=201, uid=301, lic="CC-BY-4.0"):
    base = f"https://inaturalist-open-data.s3.amazonaws.com/photos/{pid}/"
    uri = f"https://www.inaturalist.org/observations/{oid}"
    g = {"key": oid + 10000, "datasetKey": a.DATASET, "basisOfRecord": "HUMAN_OBSERVATION",
         "occurrenceID": uri, "references": uri, "taxonRank": "SPECIES",
         "taxonKey": 12, "speciesKey": 12, "species": TAX["name"], "countryCode": "BR",
         "issues": [], "eventDate": "2020-01-02T00:00:00", "day": 2, "month": 1, "year": 2020,
         "occurrenceStatus": "PRESENT", "license": "CC_BY_NC_4_0",
         "media": [{"identifier": base + "original.jpeg", "type": "StillImage",
                    "format": "image/jpeg", "license": a.LICENSE_URIS[lic], "creator": "Synthetic credit"}]}
    i = {"id": oid, "uri": uri, "taxon": {"id": 345, "rank": "species", "name": TAX["name"]},
         "community_taxon_id": 345, "quality_grade": "research", "captive": False,
         "num_identification_disagreements": 0, "place_ids": [6878, 999],
         "observed_on": "2020-01-02", "observed_on_details": {"date": "2020-01-02", "day": 2},
         "user": {"id": uid, "login": "private_synthetic_observer"}, "license_code": "cc-by-nc",
         "photos": [{"id": pid, "url": base + "square.jpeg",
                      "license_code": "cc-by" if lic == "CC-BY-4.0" else "cc0",
                      "attribution": "Synthetic attribution"}]}
    return g, i


def plan():
    return {"schema": a.PLAN, "usage": a.USAGE, "country_code": "BR",
            "inat_country_place_id": 6878, "as_of": "2026-12-30", "taxa": [TAX],
            "prior": {"photo_ids": [], "observation_ids": [], "observer_counts": {}},
            "limit": 10, "gbif_pages": [], "inat_pages": []}


class ApiPhotoIntake(unittest.TestCase):
    def test_exact_match_occurrence_license_separate(self):
        for lic in a.LICENSE_URIS:
            g, i = pair(lic=lic)
            rows, summary = a.build(plan(), [g], [i])
            self.assertEqual(summary["selected"], 1)
            self.assertEqual(rows[0]["license"], lic)
            self.assertEqual(rows[0]["original_url"], g["media"][0]["identifier"])
            self.assertEqual(rows[0]["photo_attribution"], "Synthetic attribution")
            self.assertIsNone(rows[0]["capture_group"])
            self.assertFalse(rows[0]["model_eligible"])
            self.assertEqual(rows[0]["modality"], "unknown")

    def test_gbif_occurrence_positive_status_alias_only(self):
        for value in ("PRESENT", "DETECTED"):
            g, i = pair()
            g["occurrenceStatus"] = value
            self.assertEqual(len(a.build(plan(), [g], [i])[0]), 1)
        for value in ("ABSENT", "NOT_DETECTED", "MISSING", "UNKNOWN", "present",
                      "detected", "", None, False, 1, ["DETECTED"]):
            with self.subTest(value=value):
                g, i = pair()
                g["occurrenceStatus"] = value
                rows, summary = a.build(plan(), [g], [i])
                self.assertEqual(rows, [])
                self.assertEqual(summary["reasons"]["occurrence_not_present"], 1)
        g, i = pair()
        del g["occurrenceStatus"]
        self.assertEqual(a.build(plan(), [g], [i])[0], [])

    def test_strict_record_gate(self):
        changes = [
            ("g", "datasetKey", "NHMUK-register", "wrong_dataset_or_basis"),
            ("g", "basisOfRecord", "PRESERVED_SPECIMEN", "wrong_dataset_or_basis"),
            ("g", "occurrenceID", "https://example.org/101", "unrecognized_observation_link"),
            ("g", "references", "https://www.inaturalist.org/observations/102", "conflicting_observation_link"),
            ("g", "speciesKey", 13, "target_taxon_conflict_or_unknown"),
            ("g", "taxonRank", "GENUS", "target_taxon_conflict_or_unknown"),
            ("i", "community_taxon_id", 346, "target_taxon_conflict_or_unknown"),
            ("i", "captive", None, "not_unambiguously_research_wild_agreed"),
            ("i", "captive", True, "not_unambiguously_research_wild_agreed"),
            ("i", "quality_grade", "casual", "not_unambiguously_research_wild_agreed"),
            ("i", "num_identification_disagreements", 1, "not_unambiguously_research_wild_agreed"),
            ("i", "num_identification_disagreements", False, "not_unambiguously_research_wild_agreed"),
            ("g", "countryCode", "UY", "country_disagreement_or_unknown"),
            ("g", "issues", ["COUNTRY_COORDINATE_MISMATCH"], "country_disagreement_or_unknown"),
            ("i", "place_ids", [999], "country_disagreement_or_unknown"),
            ("i", "observed_on", "2020-01-03", "date_disagreement_or_unknown"),
            ("i", "observed_on_details", {"date": "2020-01-03"}, "date_disagreement_or_unknown"),
            ("g", "eventDate", "2020-01-02/2020-03-02", "date_disagreement_or_unknown"),
            ("g", "day", 3, "date_disagreement_or_unknown"),
            ("i", "user", {}, "observer_unknown"),
            ("g", "occurrenceStatus", "ABSENT", "occurrence_not_present"),
        ]
        for which, key, value, reason in changes:
            with self.subTest(which=which, key=key, value=value):
                g, i = pair()
                (g if which == "g" else i)[key] = value
                rows, summary = a.build(plan(), [g], [i])
                self.assertEqual(rows, [])
                self.assertEqual(summary["reasons"][reason], 1)

    def test_photo_gates_not_occurrence_license(self):
        changes = [
            ("g", "license", "https://creativecommons.org/licenses/by/3.0/", "individual_license_conflict_or_unsupported"),
            ("g", "license", None, "individual_license_conflict_or_unsupported"),
            ("i", "license_code", "cc-by-nc", "individual_license_conflict_or_unsupported"),
            ("i", "license_url", "https://creativecommons.org/licenses/by/3.0/", "individual_license_conflict_or_unsupported"),
            ("i", "id", 202, "missing_or_conflicting_photo_link"),
            ("i", "url", "https://inaturalist-open-data.s3.amazonaws.com/photos/202/square.jpeg", "not_exact_original_photo_match"),
            ("i", "url", "https://inaturalist-open-data.s3.amazonaws.com/photos/201/square.jpg", "not_exact_original_photo_match"),
            ("i", "url", "https://static.inaturalist.org/photos/201/square.jpeg", "not_exact_original_photo_match"),
            ("g", "identifier", "https://static.inaturalist.org/photos/201/original.jpeg", "unrecognized_gbif_media"),
            ("g", "identifier", "https://inaturalist-open-data.s3.amazonaws.com/photos/201/large.jpeg", "not_exact_original_photo_match"),
            ("g", "identifier", "https://inaturalist-open-data.s3.amazonaws.com/photos/201/original.jpeg?x=1", "unrecognized_gbif_media"),
            ("g", "identifier", "https://evil.example/photos/201/original.jpeg", "unrecognized_gbif_media"),
            ("i", "attribution", None, "photo_credit_unknown"),
        ]
        for which, key, value, reason in changes:
            with self.subTest(which=which, key=key):
                g, i = pair()
                (g["media"][0] if which == "g" else i["photos"][0])[key] = value
                rows, summary = a.build(plan(), [g], [i])
                self.assertEqual(rows, [])
                self.assertEqual(summary["reasons"][reason], 1)

    def test_conflicts_and_prior_links(self):
        g, i = pair()
        g2, i2 = pair(oid=102)
        rows, _ = a.build(plan(), [g, g2], [i, i2])
        self.assertFalse(rows)
        # A conflicting iNat snapshot does not disappear because one version fails other gates.
        i2 = copy.deepcopy(i); i2["captive"] = True
        self.assertFalse(a.build(plan(), [g], [i, i2])[0])
        self.assertEqual(len(a.build(plan(), [g, copy.deepcopy(g)], [i, copy.deepcopy(i)])[0]), 1)
        for k, val in (("photo_ids", 201), ("observation_ids", 101)):
            p = plan(); p["prior"][k] = [val]
            self.assertFalse(a.build(p, [g], [i])[0])

    def test_any_previously_seen_photo_excludes_entire_observation(self):
        g, i = pair(101, 201, 301)
        g2, i2 = pair(101, 202, 301)
        g["media"].extend(g2["media"]); i["photos"].extend(i2["photos"])
        p = plan(); p["prior"]["photo_ids"] = [201]
        for only_inat in (False, True):
            with self.subTest(only_inat=only_inat):
                if only_inat:
                    g["media"] = g2["media"]
                    # Even an otherwise ineligible photo must preserve exposure.
                    i["photos"][0]["license_code"] = "cc-by-nc"
                rows, report = a.build(p, [g], [i])
                self.assertEqual(rows, [])
                self.assertEqual(report["reasons"]["prior_photo_in_observation"], 1)
        # Provenance may be present only on the other mirror.
        g, i = pair(101, 201, 301)
        g["media"].extend(g2["media"]); i["photos"] = i2["photos"]
        self.assertEqual(a.build(p, [g], [i])[0], [])

    def test_diversity_deterministic_no_forced_distribution(self):
        pairs = [pair(101, 201, 301), pair(102, 202, 301), pair(103, 203, 302),
                 pair(104, 204, 303)]
        g, i = pairs[0]
        gm, im = pair(101, 205, 301)
        g["media"].extend(gm["media"]); i["photos"].extend(im["photos"])
        p = plan(); p["prior"]["observer_counts"] = {"301": 3}; p["limit"] = 3
        gs, ins = zip(*pairs)
        rows, out = a.build(p, gs, ins)
        self.assertEqual([r["observation_id"] for r in rows], [103, 104, 101])
        self.assertEqual([r["photo_id"] for r in rows], [203, 204, 201])
        self.assertEqual(out["selected_new_observers"], 2)
        self.assertEqual(out["reasons"]["additional_photos_same_observation"], 1)
        self.assertEqual((rows, out), a.build(p, list(reversed(gs)), list(reversed(ins))))

    def test_v2_size_first_and_observer_species_cap(self):
        # V2's deterministic policy is fixed before pixels are inspected.
        def sized(oid, pid, uid, w, ht, tax=TAX):
            g, i = pair(oid, pid, uid)
            g.update(speciesKey=tax["gbif_species_key"], taxonKey=tax["gbif_species_key"], species=tax["name"])
            i["taxon"].update(id=tax["inat_taxon_id"], name=tax["name"])
            i["community_taxon_id"] = tax["inat_taxon_id"]
            i["photos"][0].update(original_dimensions={"width": w, "height": ht}, hidden=False, flags=[])
            return g, i
        tax2 = {"name": "Examplea alia", "gbif_species_key": 13, "inat_taxon_id": 346}
        g, i = sized(101, 201, 301, 500, 600)
        g2, i2 = sized(101, 202, 301, 1000, 1000)
        g["media"] += g2["media"]; i["photos"] += i2["photos"]
        # Same observer and species, equal areas: lower photo ID wins even
        # if the later observation comes first in input order.
        pairs = [(g, i), sized(102, 200, 301, 1250, 800), sized(103, 204, 302, 700, 500),
                 sized(104, 205, 301, 800, 800, tax2)]
        gs, ins = zip(*pairs); p = plan(); p["taxa"] = [TAX, tax2]; p["schema"] = a.PLAN_V2
        rows, summary = a.build(p, gs, ins)
        self.assertEqual([x["photo_id"] for x in rows], [200, 204, 205])
        self.assertEqual(summary["crosschecked_observations"], 4)
        self.assertEqual(summary["reasons"]["additional_observations_same_observer_species"], 1)
        self.assertEqual(summary["reasons"]["additional_photos_same_observation"], 1)
        self.assertEqual(summary["selected_observer_day_proxies"], 2)
        self.assertEqual(rows[0]["declared_original_dimensions"], {"width": 1250, "height": 800})
        self.assertFalse(summary["dimensions_verified"])
        self.assertFalse(rows[0]["model_eligible"])
        self.assertEqual((rows, summary), a.build(p, list(reversed(gs)), list(reversed(ins))))
        p["schema"] = a.PLAN
        legacy, _ = a.build(p, gs, ins)
        self.assertEqual(len(legacy), 4)
        self.assertIn(201, [x["photo_id"] for x in legacy])
        self.assertNotIn("declared_original_dimensions", legacy[0])

    def test_v2_strict_metadata_quality_not_pixels(self):
        p = plan(); p["schema"] = a.PLAN_V2
        cases = [("original_dimensions", None, "insufficient_or_invalid_declared_original_dimensions"),
                 ("original_dimensions", {"width": 399, "height": 1000}, "insufficient_or_invalid_declared_original_dimensions"),
                 ("original_dimensions", {"width": True, "height": 1000}, "insufficient_or_invalid_declared_original_dimensions"),
                 ("original_dimensions", {"width": 100000, "height": 100000}, "insufficient_or_invalid_declared_original_dimensions"),
                 ("hidden", True, "photo_hidden_flagged_or_status_unknown"),
                 ("hidden", None, "photo_hidden_flagged_or_status_unknown"),
                 ("flags", ["review"], "photo_hidden_flagged_or_status_unknown"),
                 ("flags", None, "photo_hidden_flagged_or_status_unknown")]
        for key, value, reason in cases:
            with self.subTest(key=key, value=value):
                g, i = pair(); i["photos"][0].update(original_dimensions={"width": 400, "height": 400}, hidden=False, flags=[])
                i["photos"][0][key] = value
                rows, summary = a.build(p, [g], [i]); self.assertEqual(rows, [])
                self.assertEqual(summary["reasons"][reason], 1)
        g, i = pair(); i["photos"][0].update(original_dimensions={"width": 400, "height": 400}, hidden=False, flags=[])
        self.assertEqual(len(a.build(p, [g], [i])[0]), 1)
        g["media"][0]["creator"] = None
        rows, summary = a.build(p, [g], [i]); self.assertFalse(rows)
        self.assertEqual(summary["reasons"]["gbif_creator_required_by_v2"], 1)

    def test_cli_private_pins_atomic_and_repeat(self):
        # Existing helper rejects filesystem Git markers. Tests use owner-only non-Git parent.
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            def put(name, value):
                raw = (h._canonical(value) + "\n").encode()
                path = root / name; path.write_bytes(raw); path.chmod(0o600)
                return {"file": name, "sha256": h._digest(raw)}
            g, i = pair()
            p = plan()
            p["gbif_pages"] = [put("gbif.json", {"results": [g]})]
            p["inat_pages"] = [put("inat.json", {"results": [i]})]
            pin = put("plan.json", p)["sha256"]
            cmd = [sys.executable, "-m", "finder_audit.api_photo_intake", "--private-root", d,
                   "--plan", "plan.json", "--plan-sha256", pin, "--output", "candidates.json"]
            env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
            result = subprocess.run(cmd, env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("Synthetic", result.stdout)
            self.assertNotIn("observer_id", result.stdout)
            summary = json.loads(result.stdout)
            raw = (root / "candidates.json").read_bytes()
            self.assertEqual(summary["candidate_sha256"], h._digest(raw))
            self.assertEqual((root / "candidates.json").stat().st_mode & 0o777, 0o600)
            self.assertEqual(json.loads(raw)["rows"][0]["photo_id"], 201)
            self.assertEqual(subprocess.run(cmd, env=env, capture_output=True).returncode, 2)
            self.assertEqual((root / "candidates.json").read_bytes(), raw)
            # Same private CLI with explicit V2 plan and distinct output.
            i["photos"][0].update(original_dimensions={"width": 800, "height": 500}, hidden=False, flags=[])
            p["schema"] = a.PLAN_V2
            p["inat_pages"] = [put("inat.json", {"results": [i]})]
            cmd[cmd.index("--plan-sha256") + 1] = put("plan.json", p)["sha256"]
            cmd[-1] = "candidates-v2.json"
            result = subprocess.run(cmd, env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            private = json.loads((root / "candidates-v2.json").read_bytes())
            self.assertEqual(private["schema"], a.OUTPUT_V2)
            self.assertEqual(private["rows"][0]["declared_original_dimensions"], {"width": 800, "height": 500})
            self.assertNotIn("photo_id", result.stdout)
            self.assertFalse(json.loads(result.stdout)["dimensions_verified"])
            # Corrupt a pinned raw blob, never write a replacement output.
            put("inat.json", {"results": []})
            cmd[-1] = "bad.json"
            self.assertEqual(subprocess.run(cmd, env=env, capture_output=True).returncode, 2)
            self.assertFalse((root / "bad.json").exists())

if __name__ == "__main__":
    unittest.main()
