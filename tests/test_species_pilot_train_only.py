import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"experiments"))
from species_pilot_train_only import train_indices
from finder_audit.species_engine import LABELS


class TrainingOnlyTests(unittest.TestCase):
    def test_excludes_held_out_and_duplicates(self):
        rows = [{"split": split, "label": label} for split,n in (("train",26),("val",4),("test",6))
                for label in LABELS for i in range(n)]
        decisions = ["visible_annotated_animal_no_person"]*len(rows)
        hashes = [{"file_sha256":str(i), "pixel_sha256":str(i)} for i in range(len(rows))]
        hashes[1]["pixel_sha256"]=hashes[0]["pixel_sha256"]
        selected, count = train_indices(rows,decisions,hashes)
        self.assertEqual(count, 2)
        self.assertEqual(len(selected), 24*len(LABELS))
        self.assertTrue(all(rows[i]["split"]=="train" for i in selected))
        self.assertFalse({0,1}&set(selected))
        decisions[2]="unclear_or_obscured"
        with self.assertRaisesRegex(ValueError,"Insufficient"):
            train_indices(rows,decisions,hashes)
