"""Synthetic duplicate policy: cross-location candidates withhold groups."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_duplicates as d

class DuplicateTests(unittest.TestCase):
    def test_cross_location_equal_withholds_entire_groups(self):
        rows=[
            {"split":"development","kind":"paired","label":0,"group":("a","one","eelgrass",True,"high")},
            {"split":"development","kind":"paired","label":1,"group":("a","one","eelgrass",True,"high")},
            {"split":"held","kind":"paired","label":0,"group":("b","two","eelgrass",True,"high")},
            {"split":"held","kind":"paired","label":1,"group":("b","two","eelgrass",True,"high")},
        ]
        hashes=[{"sha256":"x"},{"sha256":"y"},{"sha256":"x"},{"sha256":"z"}]
        off=(1<<64)-1
        features=[[(0,0)],[(off,off)],[(0,0)],[(off//3,off//3)]]
        excluded,result=d.exclusions(rows,hashes,features)
        self.assertEqual(excluded,[0,1,2,3])
        self.assertEqual(result["groups_withheld"],2)
        self.assertEqual(result["pair_counts"]["exact_pairs"],1)
        self.assertEqual(result["pair_counts"]["cross_split_candidate_pairs"],1)

    def test_same_location_not_certified_but_not_cross_location(self):
        rows=[{"split":"development","kind":"paired","label":i,"group":("a","one","eelgrass",True,"high")} for i in (0,1)]
        excluded,result=d.exclusions(rows,[{"sha256":"x"}]*2,[[(0,0)]]*2)
        self.assertEqual(excluded,[])
        self.assertEqual(result["groups_withheld"],0)
