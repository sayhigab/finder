"""Synthetic-only checks for the historical satellite diagnostic ranker."""
import unittest
import numpy as np
from experiments import acanthurus_historical_satellite_compare as a


def vec(x,y):
    v=np.asarray([x,y], dtype=np.float32)
    return {"dinov2":v,"combined":v}


def row(name,sha):
    return {"taxon":{"name":name},"sha256":sha*64}


class HistoricalSatelliteCompare(unittest.TestCase):
    def test_nominal_rankers_tie_and_order(self):
        rows=[row("Acanthurus z", "b"),row("Acanthurus a", "a")]
        feats=[vec(1,0),vec(1,0)]
        for method in a.METHODS:
            self.assertEqual(a.rank_label(vec(1,0),rows,feats,method),"Acanthurus a")
            self.assertEqual(a.rank_label(vec(1,0),rows[::-1],feats[::-1],method),"Acanthurus a")

    def test_centroid_is_normalized_different_from_nearest(self):
        rows=[row("Acanthurus a","a"),row("Acanthurus a","b"),row("Acanthurus z","c")]
        feats=[vec(1,0),vec(0,1),vec(.9,.4358899)]
        self.assertEqual(a.rank_label(vec(1,0),rows,feats,"dinov2_1nn"),"Acanthurus a")
        self.assertEqual(a.rank_label(vec(1,0),rows,feats,"dinov2_centroid"),"Acanthurus z")

    def test_invalid_comparison_refuses(self):
        rows=[row("Acanthurus a","a"),row("Acanthurus a","b")]
        with self.assertRaises(ValueError):a.rank_label(vec(1,0),rows,[vec(1,0),vec(-1,0)],"dinov2_centroid")
        with self.assertRaises(ValueError):a.rank_label(vec(1,0),rows,[vec(1,0)],"dinov2_1nn")
        with self.assertRaises(ValueError):a.rank_label(vec(1,0),rows,[vec(1,0),vec(0,1)],"unsupported")
        with self.assertRaises(ValueError):a.rank_label(vec(np.nan,0),rows,[vec(1,0),vec(0,1)],"dinov2_centroid")


if __name__=="__main__":
    unittest.main()
