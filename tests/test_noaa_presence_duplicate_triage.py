"""Synthetic check of the diagnostic geometry aggregation (not gate)."""
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_duplicate_triage as t

class TriageTests(unittest.TestCase):
    def test_featureless_not_evidence_of_distinctness(self):
        f=SimpleNamespace(descriptors=None)
        with patch.object(t.geo,"match_features",return_value=None) as match:
            hit,featureless=t.geometric_match([f,f],[f,f],None,None)
        self.assertFalse(hit)
        self.assertTrue(featureless)
        self.assertEqual(match.call_count,3)

    def test_one_spatial_candidate_retained(self):
        f=SimpleNamespace(descriptors=object())
        with patch.object(t.geo,"match_features",side_effect=[None,{"inliers":8}]) as match:
            hit,featureless=t.geometric_match([f,f],[f,f],None,None)
        self.assertTrue(hit)
        self.assertFalse(featureless)
        self.assertEqual(match.call_count,2)
