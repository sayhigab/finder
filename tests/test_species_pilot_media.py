import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from species_pilot_media import cross_split_exact


class SpeciesMediaTests(unittest.TestCase):
    def test_duplicate_scope(self):
        rows = [{"split": s} for s in ("train", "train", "val", "test")]
        self.assertEqual(cross_split_exact(rows, [{"pixel": x} for x in "aabc"], "pixel"), 0)
        self.assertEqual(cross_split_exact(rows, [{"pixel": x} for x in "aaba"], "pixel"), 1)
