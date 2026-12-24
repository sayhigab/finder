import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from karoo_event_candidate_review import candidates, checked_decisions, gap, summarize, CATEGORIES
from finder_audit.provenance import stable_digest


class CandidateReviewTests(unittest.TestCase):
    def test_candidate_order_and_excludes_same_event(self):
        self.assertEqual(candidates([0,0,0,0,127,63]),[
            (0,0,3),(0,1,3),(0,2,3),(6,0,5),(6,1,5),(6,2,5)])

    def test_complete_ordered_decisions(self):
        pairs=[(0,0,3),(1,1,4)]
        doc={"candidate_digest":stable_digest(pairs),
             "decisions":[{"candidate":1,"observation":CATEGORIES[0]},
                          {"candidate":2,"observation":CATEGORIES[1]}]}
        self.assertEqual(checked_decisions(doc,pairs),list(CATEGORIES[:2]))
        for changed in (dict(doc,candidate_digest="wrong"),
                        dict(doc,decisions=doc["decisions"][:1]),
                        dict(doc,decisions=list(reversed(doc["decisions"]))),
                        dict(doc,decisions=[doc["decisions"][0],{"candidate":2,"observation":None}])):
            with self.assertRaises(ValueError):
                checked_decisions(changed,pairs)

    def test_frame_and_event_support_mixed(self):
        selected=[{"event":str(i),"location":"camera","split":"train" if i==0 else "seen_test"} for i in range(3)]
        clock={str(i):{"group":"camera","clock_id":"clock","split":"train" if i==0 else "test",
                      "start_seconds":str(i*60),"end_seconds":str(i*60)} for i in range(3)}
        result=summarize(selected,[(0,0,3),(1,1,4),(2,3,6)],list(CATEGORIES),clock)
        self.assertEqual(result["all"]["frame_pairs"]["total"],3)
        self.assertEqual(result["all"]["event_pairs"]["total"],2)
        self.assertEqual(result["cross_partition"]["event_pairs"]["observations"],{"mixed_observations":1})
        self.assertEqual(result["cross_partition"]["frame_pairs"]["within_threshold"][1]["pairs"],2)
        self.assertEqual(result["same_partition"]["frame_pairs"]["total"],1)
        clock["1"]["clock_id"]=""
        self.assertIsNone(gap(clock["0"],clock["1"]))
        self.assertEqual(summarize(selected,[(0,0,3)],[CATEGORIES[0]],clock)["all"]["event_pairs"]["unknown_clock_pairs"],1)
        clock["1"]["group"]="wrong"
        with self.assertRaises(ValueError):
            summarize(selected,[(0,0,3)],[CATEGORIES[0]],clock)
