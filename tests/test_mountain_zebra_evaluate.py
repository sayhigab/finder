import sys
from pathlib import Path
import unittest
import tempfile

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from mountain_zebra_pilot_evaluate import masks,fit_compare


class MountainZebraEvaluateTests(unittest.TestCase):
    def test_fixed_support_and_fit(self):
        events=[]
        for s,(shared,changes,test) in enumerate(((17,3,83),(20,0,6),(20,0,44),(18,2,45)),1):
            for role,n in (("shared",shared),("far_only",changes),("near_only",changes),("test",test)):
                for _ in range(n):
                    events.append(dict(event=str(len(events)),stratum=s,role=role,label_ordinal=1+(s-1)%2))
        a,b,t=masks(events)
        self.assertEqual((int(a.sum()),int(b.sum()),int(t.sum())),(80,80,178))
        matrix=np.array([[e["label_ordinal"],e["stratum"]/10] for e in events],dtype=float)
        with tempfile.TemporaryDirectory() as d:
            output=Path(d)/"private"
            result=fit_compare(matrix,events,output)
            self.assertTrue((output/"metadata.csv").is_file())
            self.assertTrue((output/"first.csv").is_file())
            self.assertTrue((output/"second.csv").is_file())
        self.assertEqual(result["paired_test"]["events"],178)
        self.assertEqual(result["paired_test"]["both_correct"],178)
        self.assertEqual(result["paired_test"]["accuracy_difference"],0)
        events[0]["role"]="test"
        with self.assertRaises(ValueError):masks(events)
