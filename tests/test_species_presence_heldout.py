import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_presence_heldout_selection import choose_pairs
from species_presence_heldout_evaluate import ACCEPT, metrics, review_pairs, upper95


def row(loc, label, idx, split="val"):
    return {"location":loc,"label":label,"split":split,"image_id":str(idx),
            "sequence":str(idx),"path":f"{idx}.jpg","bbox":None if label=="empty" else [0,0,1,1]}


class HeldoutPresenceTests(unittest.TestCase):
    def test_metadata_pair_selection_prioritizes_fresh_location_and_excludes_events(self):
        x="cuniculus paca"
        a,b,c,d,e=[row("old",x,1),row("old","empty",2),row("fresh",x,3),
                   row("fresh","empty",4),row("unmatched",x,5)]
        previous=[row("old",x,6)]
        eligible={("val",x):[a,c,e],("val","empty"):[b,d]}
        selected,counts=choose_pairs(eligible,previous,limit=1)
        self.assertEqual(selected,[c,d])
        self.assertEqual(counts["val"]["eligible_locations"],2)
        self.assertEqual(counts["val"]["new_location_count"],1)
        selected,counts=choose_pairs(eligible,previous+[c],limit=2)
        self.assertEqual(selected,[a,b])
        self.assertEqual(counts["val"]["selected_previous_locations"],1)

    def test_empty_missing_drops_entire_pair_and_rejects_invalid_review(self):
        rows=[row("a","cuniculus paca",1),row("a","empty",2),
              row("b","cuniculus paca",3),row("b","empty",4)]
        evidence=[{"ordinal":i,"hashes":{}} for i in range(1,5)]
        decisions=list(ACCEPT)*2
        self.assertEqual(review_pairs(rows,evidence,decisions,{2}),[2])
        self.assertEqual(review_pairs(rows,evidence,decisions,set()),[0,2])
        evidence[1]={"ordinal":2,"unavailable":True}
        with self.assertRaises(ValueError):
            review_pairs(rows,evidence,decisions,set())
        decisions[1]="unavailable"
        self.assertEqual(review_pairs(rows,evidence,decisions,set()),[2])

    def test_fixed_diagnostics_not_calibrated(self):
        m=metrics([(.9,.8),(.6,.1),(.2,.2)])
        self.assertEqual(m["paired_ranking_correct"],2)
        self.assertEqual(m["ties"],1)
        self.assertEqual(m["cutoffs"]["0.8"]["false_positive"],1)
        self.assertEqual(m["cutoffs"]["0.95"]["true_positive"],0)
        self.assertEqual(m["status"],"exploratory")
        self.assertAlmostEqual(upper95(0,29),1-.05**(1/29))
        self.assertEqual(upper95(3,3),1)
        self.assertEqual(metrics([])["n_pairs"],0)
        for bad in ([(math.nan,.5)],[(1.1,.2)],[(.1,)]):
            with self.assertRaises(ValueError):
                metrics(bad)

class IslandPresenceTests(unittest.TestCase):
    def test_timestamp_pair_boundaries_and_determinism(self):
        from datetime import datetime,timedelta
        from species_presence_island_selection import pair_location
        t=datetime(2020,1,1,12)
        a=row("a","cat",1,split="external")
        near=row("a","empty",2,split="external")
        matched=row("a","empty",3,split="external")
        far=row("a","empty",4,split="external")
        blanks=[(t+timedelta(minutes=29),near),(t+timedelta(minutes=30),matched),
                (t+timedelta(hours=2,seconds=1),far)]
        self.assertEqual(pair_location([(t,a)],blanks),[a,matched])
        self.assertEqual(pair_location([(t,a)],list(reversed(blanks))),[a,matched])
        self.assertEqual(pair_location([(t,a)],blanks[:1]),[])

    def test_exact_duplicate_pairs_are_excluded_across_selected_locations(self):
        from species_presence_island_evaluate import exact_within
        h=[{"file_sha256":"a","pixel_sha256":"p"},{"file_sha256":"b","pixel_sha256":"p"},
           {"file_sha256":"c","pixel_sha256":"q"},{"file_sha256":"c","pixel_sha256":"r"},
           {"file_sha256":"e","pixel_sha256":"s"}]
        self.assertEqual(exact_within(h,[1,2,5,6,9]),{1,2,5,6})
