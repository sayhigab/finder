import unittest
import json
import random
from finder_audit.paired_event_accuracy import paired_event_accuracy


class PairedEventAccuracyTests(unittest.TestCase):
    def test_imbalanced_strata_and_pair_states(self):
        r=paired_event_accuracy([("x","private-a","a","a","a"),
                                 ("y","private-a","a","a","b"),
                                 ("z","private-a","a","b","a"),
                                 ("w","private-b","a","b","b")])
        self.assertEqual([r[k] for k in ("both_correct","first_only_correct","second_only_correct","both_incorrect")],[1,1,1,1])
        self.assertEqual(r["first_accuracy"],0.5)
        self.assertAlmostEqual(r["first_macro_stratum_accuracy"],1/3)
        self.assertEqual(r["accuracy_difference"],0)
        self.assertNotIn("private-a",json.dumps(r))

    def test_independent_reference(self):
        rng=random.Random(431)
        for _ in range(200):
            rows=[(str(i),str(rng.randrange(4)),*map(str,(rng.randrange(3),rng.randrange(3),rng.randrange(3)))) for i in range(rng.randrange(1,90))]
            result=paired_event_accuracy(rows)
            a=[r[2]==r[3] for r in rows];b=[r[2]==r[4] for r in rows]
            self.assertEqual(result["first_correct"],sum(a))
            self.assertEqual(result["second_correct"],sum(b))
            self.assertEqual(result["accuracy_difference"],(sum(b)-sum(a))/len(a))
            self.assertEqual(result["first_only_correct"],sum(x and not y for x,y in zip(a,b)))
            self.assertEqual(result["second_only_correct"],sum(y and not x for x,y in zip(a,b)))

    def test_invalid_support(self):
        for rows in ([],[("a","x","y","y","")],[("a","x","y","y","y")]*2,[("a","","y","y","y")]):
            with self.assertRaises(ValueError):paired_event_accuracy(rows)
