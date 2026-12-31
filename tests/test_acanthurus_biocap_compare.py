"""Synthetic-only unit checks for the three-encoder comparison."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np

SPEC = importlib.util.spec_from_file_location(
    "acanthurus_biocap_compare", Path(__file__).resolve().parents[1] /
    "experiments" / "acanthurus_biocap_compare.py")
comparison = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(comparison)


def row(i, label, credit=None, event=None):
    return {"record_id": f"row{i}", "asset_url": f"https://fixture.invalid/{i}",
            "sha256": f"{i:064x}", "photo_credit": credit or f"credit {i}",
            "source_event": event or f"event {i}", "taxon": {"name": label}}


def features(vectors):
    return [{view: {method: np.asarray(vector, dtype=np.float32)
                     for method in comparison.METHODS} for view in comparison.VIEWS}
            for vector in vectors]


class BioCAPComparisonTest(unittest.TestCase):
    def test_same_credit_is_not_a_neighbor_or_centroid_support(self):
        rows = [row(1, "Acanthurus bahianus", "credit A"),
                row(2, "Acanthurus bahianus", "credit A"),
                row(3, "Acanthurus tractus")]
        result = comparison.compare(rows, features([[1, 0], [1, 0], [0, 1]]), rows)
        self.assertEqual(result["nearest"]["supported_queries"], 0)
        self.assertEqual(result["nearest"]["queries_without_nominal_match"], 2)
        for view in comparison.VIEWS:
            for method in comparison.METHODS:
                self.assertEqual(result["centroid"][view][method]["supported"], 0)

    def test_same_event_is_not_support_and_control_is_not_a_query(self):
        rows = [row(1, "Acanthurus bahianus", event="same"),
                row(2, "Acanthurus bahianus", event="same"),
                row(3, "Acanthurus tractus"), row(4, "Acanthurus tractus")]
        result = comparison.compare(rows, features([[1, 0], [1, 0], [0, 1], [0, 1]]), rows)
        self.assertEqual(result["nearest"]["target_assets"], 2)
        self.assertEqual(result["nearest"]["control_assets"], 2)
        self.assertEqual(result["nearest"]["supported_queries"], 0)

    def test_transitive_bridge_excluded_from_nearest_and_centroid(self):
        rows = [row(1, "Acanthurus bahianus"), row(2, "Acanthurus bahianus"),
                row(3, "Acanthurus tractus")]
        bridge = row(4, "Acanthurus bahianus", credit=rows[0]["photo_credit"],
                     event=rows[1]["source_event"])
        result = comparison.compare(rows, features([[1, 0], [1, 0], [0, 1]]), rows+[bridge])
        self.assertEqual(result["nearest"]["supported_queries"], 0)
        for view in comparison.VIEWS:
            for method in comparison.METHODS:
                self.assertEqual(result["centroid"][view][method]["supported"], 0)

    def test_each_encoder_and_view_use_same_supported_queries(self):
        rows = [row(1, "Acanthurus bahianus"), row(2, "Acanthurus bahianus"),
                row(3, "Acanthurus chirurgus"), row(4, "Acanthurus chirurgus"),
                row(5, "Acanthurus tractus")]
        result = comparison.compare(rows, features([[1, 0], [1, 0], [0, 1], [0, 1], [-1, 0]]), rows)
        self.assertEqual(result["nearest"]["supported_queries"], 4)
        for view in comparison.VIEWS:
            for method in comparison.METHODS:
                self.assertEqual(result["nearest"]["comparisons"][view][method],
                                 {"nominal_neighbor_hits": 4, "supported_queries": 4})
                value = result["centroid"][view][method]
                self.assertEqual(value["nominal_hits"], 4)
                self.assertEqual(value["supported"], 4)
                self.assertNotIn("Acanthurus tractus", value["by_source_label"])
                self.assertEqual(value["by_source_label"]["Acanthurus bahianus"],
                                 {"hits": 2, "supported": 2})


if __name__ == "__main__":
    unittest.main()
