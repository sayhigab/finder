"""Synthetic tests: aggregate label provenance without leaking any token."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location(
    "inat_label_support_compare", Path(__file__).resolve().parents[1] /
    "experiments" / "inat_label_support_compare.py")
m = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(m)


def t(i):
    return f"{i:064x}"


def row(i, species, identifiers, year=2025, photos=1):
    return {"observation_token": t(i), "species": species, "year": year,
            "open_photos": photos, "exact_nonobserver_tokens": [t(k) for k in identifiers]}


class IdentifierSupportTest(unittest.TestCase):
    def create(self):
        return {"schema": m.SCHEMA, "usage": "metadata_prioritization_only",
                "observations": [row(100, "Acanthurus bahianus", [1, 2, 3], photos=2),
                                 row(101, "Acanthurus bahianus", [1]),
                                 row(102, "Acanthurus chirurgus", [1, 4], year=2022)],
                "evidence": [{"identifier_token": t(2), "tier": m.TIERS[0]},
                             {"identifier_token": t(3), "tier": m.TIERS[1]}]}

    def test_concentration_and_signals_are_distinct(self):
        result = m.compare(self.create())
        self.assertEqual(result["observations"], 3)
        self.assertEqual(result["total_exact_nonobserver_votes"], 6)
        self.assertEqual(result["top_three_exact_nonobserver_votes"], 5)
        b = result["by_species"]["Acanthurus bahianus"]
        self.assertEqual(b["at_least_two_exact_nonobserver"], 1)
        self.assertEqual(b["at_least_two_after_removing_top_one"], 1)
        self.assertEqual(b["at_least_two_after_removing_top_three"], 0)
        self.assertEqual(b["zero_after_removing_top_three"], 2)
        self.assertEqual(b["any_science_signal"], 1)
        self.assertEqual(b["two_plus_science_signal_tokens"], 1)
        self.assertEqual(b["declared_public_evidence_signals"][m.TIERS[0]]["open_photos"], 2)
        self.assertFalse(result["scientific_label_verified"])
        serialized = json.dumps(result)
        for i in (1, 2, 3, 4, 100, 101, 102):
            self.assertNotIn(t(i), serialized)

    def test_unknown_evidence_and_repeated_observations_block(self):
        original = self.create()
        for mutator in (lambda x: x["evidence"].append({"identifier_token": t(99), "tier": m.TIERS[0]}),
                        lambda x: x["evidence"].append(copy.deepcopy(x["evidence"][0])),
                        lambda x: x["observations"].append(copy.deepcopy(x["observations"][0])),
                        lambda x: x["observations"][0]["exact_nonobserver_tokens"].append(t(1))):
            with self.subTest(mutator=mutator):
                instance = copy.deepcopy(original)
                mutator(instance)
                with self.assertRaises(m.h.NasoFieldError):
                    m.compare(instance)

    def test_no_votes_is_not_confirmed(self):
        x = self.create()
        x["observations"] = [row(100, "Acanthurus bahianus", [])]
        x["evidence"] = []
        result = m.compare(x)
        self.assertEqual(result["by_species"]["Acanthurus bahianus"]["zero_after_removing_top_three"], 1)
        self.assertEqual(result["public_evidence_tokens_supplied"], 0)
        self.assertFalse(result["model_eligible"])
        self.assertFalse(result["independence_certified"])


if __name__ == "__main__":
    unittest.main()
