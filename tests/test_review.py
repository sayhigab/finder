import csv
import json
from pathlib import Path
import tempfile
import unittest
from finder_audit.review import summarize_review
from finder_audit.dataset_scan import write_scan

class ReviewTests(unittest.TestCase):
    def prep(self,p):
        r={"near_duplicates":{"candidates":[{"first_sample":1,"second_sample":2,
            "first_split":"train","second_split":"test","hamming_distance":3,
            "secondary_hamming_distance":8}],"search_complete":True}}
        write_scan(r,p)
        return p/"scan.json",p/"review.csv"

    def test_valid_review_and_no_notes_leak(self):
        with tempfile.TemporaryDirectory() as d:
            scan,review=self.prep(Path(d)/"out")
            with review.open() as f: rows=list(csv.DictReader(f))
            rows[0]["decision"]="distinct";rows[0]["notes"]="private location"
            with review.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
            result=summarize_review(scan,review)
            self.assertEqual(result["decision_counts"]["distinct"],1)
            self.assertEqual(result["reviewed_count"],1)
            self.assertNotIn("private location",json.dumps(result))

    def test_changed_pair_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            scan,review=self.prep(Path(d)/"out")
            with review.open() as f: rows=list(csv.DictReader(f))
            rows[0]["second_sample"]="7"
            with review.open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
            with self.assertRaisesRegex(ValueError,"Changed"): summarize_review(scan,review)

    def test_blank_is_unreviewed(self):
        with tempfile.TemporaryDirectory() as d:
            scan,review=self.prep(Path(d)/"out")
            result=summarize_review(scan,review)
            self.assertEqual(result["decision_counts"]["unreviewed"],1)
            self.assertEqual(result["reviewed_count"],0)
