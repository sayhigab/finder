from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).parents[1]/"experiments"))
import afsc_trawl_stress_probe as stress


class ProbeTests(unittest.TestCase):
    def test_macro_tow_not_micro_and_pairs_separate(self):
        rows=[{"group":["2025",str(tow),str(vid),"clip"],"label":label}
              for tow,vid in [(1,1),(2,2),(2,3)] for label in (0,1)]
        result=stress.evaluate(rows,[-1,1,1,-1,1,-1],0.)
        self.assertAlmostEqual(result["all"]["balanced_accuracy"],1/3)
        self.assertEqual(result["macro_tow_balanced_accuracy"],.5)
        self.assertEqual(result["paired_order"],{"fish_higher":1,"empty_higher":2})

    def test_missing_pair_rejected(self):
        rows=[{"group":["2025","1","1","clip"],"label":0},
              {"group":["2025","1","2","clip"],"label":1}]
        with self.assertRaisesRegex(ValueError,"Incomplete pair"):
            stress.evaluate(rows,[0,1],0.)
