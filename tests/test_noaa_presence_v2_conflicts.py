"""Synthetic conflict graph and quota solver checks."""
import importlib.util
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_v2_conflicts as v

class ConflictTests(unittest.TestCase):
    def test_cross_location_hash_and_same_location_exact_conflicts(self):
        rows=[]
        for loc,group in (("a","x"),("a","y"),("b","z")):
            for label in (0,1):rows.append({"group":(loc,group,1,True,"high"),"label":label})
        sha=[{"sha256":x} for x in ("a","b","a","c","d","e")]
        high=(1<<64)-1
        hashes=[[(0,0)],[(high,high)],[(high//3,high//3)],[(high//5,high//5)],[(0,0)],[(high//7,high//7)]]
        keys,groups,edges,invalid,counts=v.conflict_graph(rows,sha,hashes)
        self.assertEqual(len(keys),3)
        index={key:i for i,key in enumerate(keys)}
        self.assertIn(tuple(sorted((index[("a","x",1,True,"high")],index[("a","y",1,True,"high")]))),edges)
        self.assertIn(tuple(sorted((index[("a","x",1,True,"high")],index[("b","z",1,True,"high")]))),edges)
        self.assertFalse(invalid)
    @unittest.skipUnless(importlib.util.find_spec("scipy"),"optional solver")
    def test_exact_quota_and_conflict(self):
        keys=[("a","1"),("a","2"),("b","3"),("b","4")]
        chosen,result=v.solve_quota(keys,{(0,2)},set(),quotas=(2,1),seconds=10)
        self.assertEqual(result["quota"],1)
        self.assertTrue(result["larger_quotas_proven_infeasible"])
        self.assertEqual(len(chosen),2)
        self.assertFalse({0,2}<=chosen)
    @unittest.skipUnless(importlib.util.find_spec("scipy"),"optional solver")
    def test_no_feasible_quota(self):
        keys=[("a","1"),("b","2")]
        chosen,result=v.solve_quota(keys,{(0,1)},set(),quotas=(1,),seconds=10)
        self.assertFalse(chosen);self.assertIsNone(result["quota"])
        self.assertTrue(result["attempts"][0]["infeasible_proven"])
