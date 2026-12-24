import random
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from mountain_zebra_pilot_selection import select
from mountain_zebra_pilot_media import crossing_roles


class MountainZebraPilotTests(unittest.TestCase):
    def test_balanced_roles_boundary_and_fixed_test(self):
        rows=[];labels={}
        def add(group,split,label,start,end=None):
            event=str(len(rows));labels[event]=label
            rows.append(dict(event_id=event,group=group,split=split,clock_id="c",
                             start_seconds=str(start),end_seconds=str(end if end is not None else start)))
            return event
        near=[]
        late=[]
        for group in ("A","B"):
            # Earlier unselected-label test determines boundary.
            add(group,"test","",100000)
            for label in ("a","b"):
                for i in range(24):add(group,"train",label,i)
                for i in range(5):add(group,"test",label,100010+i)
                near.append(add(group,"train",label,13600))  # exactly 24h
                late.append(add(group,"train",label,100000))  # exactly cutoff
        a,strata,screen,pair,keys,domains=select(rows,labels)
        self.assertEqual(pair,("a","b"))
        self.assertEqual(domains,2)
        self.assertEqual(screen["qualifying_label_pairs"],1)
        self.assertEqual(len([x for x in a.values() if x[1]=="test"]),20)
        self.assertEqual(len([x for x in a.values() if x[1]=="shared"]),76)
        self.assertEqual(len([x for x in a.values() if x[1]=="far_only"]),4)
        self.assertTrue(all(a[x][1]=="near_only" for x in near))
        self.assertTrue(all(x not in a for x in late))
        self.assertTrue(all(s["far_train"]==s["near_train"]==20 for s in strata))
        random.Random(25).shuffle(rows)
        self.assertEqual(a,select(rows,labels)[0])

    def test_arm_crossing_not_train_arm_overlap(self):
        self.assertEqual(crossing_roles("test","shared"),("far","near"))
        self.assertEqual(crossing_roles("near_only","test"),("near",))
        self.assertEqual(crossing_roles("far_only","test"),("far",))
        self.assertEqual(crossing_roles("far_only","near_only"),())
        self.assertEqual(crossing_roles("test","test"),())
        with self.assertRaises(ValueError): crossing_roles("other","test")
