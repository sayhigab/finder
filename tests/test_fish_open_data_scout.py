import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy

SCRIPT = Path(__file__).resolve().parents[1] / "tools/fish_open_data_scout.py"
spec = importlib.util.spec_from_file_location("scout", SCRIPT)
scout = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scout)

TARGETS = [{"scientific_name": "Genus alpha", "taxon_id": 123},
           {"scientific_name": "Genus beta", "taxon_id": 124}]
NAMES = scout.targets(TARGETS)


def row(n=1, tid=123, name="Genus alpha", photo=999):
    return {"id": n, "taxon": {"id": tid, "name": name, "rank": "species", "is_active": True},
            "community_taxon_id": tid, "quality_grade": "research", "captive": False,
            "num_identification_disagreements": 0, "user": {"id": 888}, "observed_on": "2024-01-02",
            "place_ids": [6878], "geojson": {"type": "Point", "coordinates": [-41.25, -23.25]},
            "obscured": False, "positional_accuracy": 10,
            "photos": [{"id": photo, "license_code": "cc-by", "attribution": "PRIVATE CREDIT 777",
                        "url": "https://example.test/PRIVATE", "hidden": False}]}


def snapshot(a=(), b=()):
    def page(r):
        return [{"page": 1, "per_page": 200, "total_results": len(r), "results": list(r)}]
    return {"schema_version": 1, "query": scout.PARAMS.copy(),
            "pages_by_taxon": {"123": page(a), "124": page(b)}}


class ScoutTests(unittest.TestCase):
    def run_scout(self, a=(), b=()):
        return scout.scout(snapshot(a, b), NAMES)

    def test_counts_and_proxies(self):
        a, b = row(), row(2, photo=1000)
        b["photos"][0]["license_code"] = "cc0"
        r = self.run_scout([a, b])
        x = r["species"]["Genus alpha"]
        self.assertEqual(x["strict_metadata_observations"], 2)
        self.assertEqual(x["unique_permissive_photo_ids"], 2)
        self.assertEqual(x["photo_license_counts"], {"cc0": 1, "cc-by": 1})
        self.assertEqual(x["observer_day_proxies"], 1)
        self.assertEqual(x["distinct_coarse_site_proxies"], 1)
        self.assertFalse(r["model_eligible"])
        self.assertNotIn("PRIVATE", json.dumps(r))

    def test_duplicate_photo_quarantine_both_even_rejected(self):
        good = row()
        bad = row(2, 124, "Genus beta")
        bad["taxon"]["is_active"] = False
        r = self.run_scout([good], [bad])
        self.assertEqual(r["shared_photo_ids_quarantined"], 1)
        self.assertEqual(sum(x["strict_metadata_observations"] for x in r["species"].values()), 0)
        self.assertEqual(self.run_scout([good, row(2)])["species"]["Genus alpha"]["strict_metadata_observations"], 0)

    def test_exact_taxonomy(self):
        for mutate in (lambda x: x["taxon"].update(id=125),  # homonymous name, wrong ID
                       lambda x: x["taxon"].update(name="Genus beta"),
                       lambda x: x["taxon"].update(rank="subspecies"),
                       lambda x: x.update(community_taxon_id=124),
                       lambda x: x["taxon"].pop("is_active")):
            x = row()
            mutate(x)
            self.assertEqual(self.run_scout([x])["species"]["Genus alpha"]["strict_metadata_observations"], 0)

    def test_required_fields(self):
        for k in ("captive", "num_identification_disagreements", "observed_on", "user",
                  "place_ids", "geojson", "obscured", "positional_accuracy"):
            x = row()
            del x[k]
            self.assertEqual(self.run_scout([x])["species"]["Genus alpha"]["strict_metadata_observations"], 0)
        for k in ("license_code", "attribution", "id"):
            x = row()
            del x["photos"][0][k]
            self.assertEqual(self.run_scout([x])["species"]["Genus alpha"]["strict_metadata_observations"], 0)

    def test_truncated_wrong_query_and_duplicate_obs(self):
        s = snapshot([row()])
        s["pages_by_taxon"]["123"][0]["total_results"] = 2
        with self.assertRaises(ValueError):
            scout.scout(s, NAMES)
        s = snapshot([row()])
        s["query"]["place_id"] = 1
        with self.assertRaises(ValueError):
            scout.scout(s, NAMES)
        with self.assertRaises(ValueError):
            self.run_scout([row(), row(photo=1000)])
        with self.assertRaises(ValueError):
            scout.targets([TARGETS[0], {"scientific_name":"Genus alpha", "taxon_id": 999}])
        r = self.run_scout([row()], [row(tid=124, name="Genus beta", photo=1000)])
        self.assertEqual(r["shared_observation_ids_quarantined"], 1)
        self.assertEqual(sum(x["strict_metadata_observations"] for x in r["species"].values()), 0)

    def test_entry_point_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            t, s = Path(d)/"targets", Path(d)/"snapshot"
            t.write_text(json.dumps(TARGETS))
            s.write_text(json.dumps(snapshot([row()])))
            cmd = [sys.executable, str(SCRIPT), "--targets", str(t), "--snapshot", str(s)]
            good = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertNotIn("PRIVATE", good.stdout)
            self.assertEqual(json.loads(good.stdout)["species"]["Genus alpha"]["strict_metadata_observations"], 1)
            bad = snapshot([row()])
            bad["pages_by_taxon"]["123"][0]["total_results"] = 5
            s.write_text(json.dumps(bad))
            failed = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertEqual(failed.stdout, "")
            self.assertNotIn("PRIVATE", failed.stderr)
