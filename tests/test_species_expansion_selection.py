import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_expansion_selection import choose_expansion
from species_pilot_selection import KNOWN


def row(label, event, loc, split="train"):
    return {"label":label,"sequence":event,"image_id":event,"path":event,
            "location":loc,"split":split,"bbox":None if label=="empty" else [1,1,2,2]}


class ExpansionTests(unittest.TestCase):
    def test_prefer_new_cameras_and_exclude_old_events(self):
        label=KNOWN[0]
        prior=[row(label,"old","a")]
        eligible={("train",label):[row(label,"old","a"),row(label,"b1","b"),
                                      row(label,"b2","b"),row(label,"c1","c"),
                                      row(label,"a1","a"),row(label,"z","z","test")],
                  ("train","empty"):[row("empty","blank1","a"),row("empty","blank2","b"),
                                     row("empty","blank3","b"),row("empty","blank4","c")]}
        chosen,stats=choose_expansion(eligible,prior,quota=2,blank_quota=10)
        self.assertEqual({r["location"] for r in chosen},{"b","c"})
        self.assertEqual(stats["blank_candidate_locations"],2)
        self.assertEqual(stats["new_animal_locations"],2)
        self.assertEqual(len(chosen),4)
        reverse={k:list(reversed(v)) for k,v in eligible.items()}
        self.assertEqual(choose_expansion(reverse,prior,quota=2,blank_quota=10),(chosen,stats))

    def test_two_per_location_and_no_backfill(self):
        label=KNOWN[0]
        eligible={("train",label):[row(label,str(i),"same") for i in range(5)]}
        chosen,stats=choose_expansion(eligible,[],quota=30)
        self.assertEqual(len(chosen),2)
        self.assertEqual(stats["available_events"][label],5)
