import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

spec=importlib.util.spec_from_file_location("review_candidates",Path(__file__).resolve().parents[1]/"experiments/review_candidates.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class LockedReviewTests(unittest.TestCase):
    def test_review_prioritizes_cross_camera_distance_zero_and_is_bounded(self):
        samples=[SimpleNamespace(group="a" if i%2==0 else "b") for i in range(80)]
        def pair(i,j,dist):
            return {"first_sample":i,"second_sample":j,"hamming_distance":dist}
        pairs=[pair(i,i+1,0) for i in range(1,51,2)]
        pairs.extend(pair(i,i+1,2) for i in range(51,70,2))
        pairs.extend(pair(i,i+2,1) for i in range(1,51,2))
        result=module.choose_pairs(list(reversed(pairs)),samples)
        self.assertEqual(len(result),40)
        self.assertTrue(all(x["hamming_distance"]==0 for x in result[:20]))
        self.assertEqual(len({(x["first_sample"],x["second_sample"]) for x in result}),40)
        self.assertEqual(module.choose_pairs(pairs,samples),result)
