import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from species_pilot_selection import choose, group_map, safe_path, valid_box


class SpeciesPilotSelectionTests(unittest.TestCase):
    def test_location_is_exclusive(self):
        self.assertEqual(group_map({"train": ["A"], "val": ["B"], "test": ["C"]}),
                         {"A": "train", "B": "val", "C": "test"})
        with self.assertRaises(ValueError):
            group_map({"train": ["A"], "val": ["A"], "test": []})

    def test_path_and_geometry(self):
        self.assertTrue(safe_path("animals/0001/a.jpg"))
        for path in ("../animals/a.jpg", "/animals/a.jpg", "animals/../a.jpg",
                     "animals//a.jpg", "animals/a.exe", "human/a.jpg", "animals\\a.jpg"):
            self.assertFalse(safe_path(path))
        self.assertTrue(valid_box([0, 1, 3, 4], 3, 5))
        for box in ([0, 1, 4, 4], [-1, 0, 1, 1], [0, 0, 0, 1],
                    [0, 0, float("inf"), 1], [False, 0, 1, 1]):
            self.assertFalse(valid_box(box, 3, 5))

    def test_deterministic_event_and_location_cap(self):
        rows = [{"image_id": f"{i}-{j}", "sequence": str(i), "location": str(i//3)}
                for i in range(9) for j in range(3)]
        first = choose(rows, 6, 2)
        random.Random(42).shuffle(rows)
        self.assertEqual(first, choose(rows, 6, 2))
        self.assertEqual(len({r["sequence"] for r in first}), 6)
        self.assertEqual([sum(r["location"] == str(i) for r in first) for i in range(3)], [2]*3)
        with self.assertRaises(ValueError):
            choose(rows, 7, 2)



if __name__ == "__main__":
    unittest.main()
