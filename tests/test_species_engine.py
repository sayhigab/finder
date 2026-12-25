import unittest
import numpy as np
from finder_audit.species_engine import (
    BACKBONE_NAME, BACKBONE_SHA256, FEATURES, LABELS, SCHEMA, SpeciesHead
)


def fixture(threshold=0.95):
    return {"schema": SCHEMA, "backbone": BACKBONE_NAME,
            "backbone_sha256": BACKBONE_SHA256, "labels": list(LABELS),
            "mean": [0]*FEATURES, "scale": [1]*FEATURES,
            "coef": [[0]*FEATURES for _ in LABELS],
            "intercept": [10, 0, 0, 0, 0, 0], "threshold": threshold}


class SpeciesHeadTests(unittest.TestCase):
    def test_deterministic_order_and_abstention(self):
        vector = np.zeros(FEATURES)
        answer = SpeciesHead(fixture()).classify(vector)
        self.assertEqual(answer["scientific_name"], LABELS[0])
        self.assertEqual(len(answer["candidates"]), 3)
        self.assertEqual(SpeciesHead(fixture(None)).classify(vector)["status"], "abstain")
        weak = fixture()
        weak["intercept"] = [0]*len(LABELS)
        self.assertIsNone(SpeciesHead(weak).classify(vector)["scientific_name"])

    def test_reject_invalid_artifact(self):
        for replacement in ({"schema": "other"}, {"scale": [0]*FEATURES},
                            {"threshold": float("nan")}, {"labels": list(reversed(LABELS))},
                            {"mean": [float("inf")]*FEATURES}, {"coef": [[1]]}):
            with self.assertRaises(ValueError):
                SpeciesHead(dict(fixture(), **replacement))
        with self.assertRaises(ValueError):
            SpeciesHead(fixture()).classify([0, 1])
        with self.assertRaises(ValueError):
            SpeciesHead(fixture()).classify(np.zeros(FEATURES), top_k=0)

    def test_training_only_cannot_be_accepted(self):
        payload = dict(fixture(None), status="unvalidated_training_only")
        result = SpeciesHead(payload).classify(np.zeros(FEATURES))
        self.assertEqual(result["status"], "abstain")
        self.assertIn("Unvalidated", result["score_note"])
        with self.assertRaisesRegex(ValueError, "must abstain"):
            SpeciesHead(dict(payload, threshold=.5))
