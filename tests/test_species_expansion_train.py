import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_expansion_train import dedup
from species_expansion_match_selection import choose_matches, VISIBLE, BLANK
from species_pilot_selection import KNOWN


def entry(label, a, b):
    return ({"label":label},Path("private.jpg"),{"file_sha256":a,"pixel_sha256":b})


class ExpansionTrainTest(unittest.TestCase):
    def test_transitive_exact_duplicate_and_conflict(self):
        a,b,c=entry("x","one","first"),entry("x","one","second"),entry("y","two","second")
        d,e=entry("x","three","third"),entry("x","four","third")
        keep,dropped,conflicts=dedup([a,b,c,d,e])
        self.assertEqual(keep,[d])
        self.assertEqual((dropped,conflicts),(4,3))

    def test_supplement_only_missing_side(self):
        def row(label,n,loc):
            return {"label":label,"split":"train","sequence":n,"image_id":n,"path":n,"location":loc}
        label=KNOWN[0]
        animal=row(label,"a","A"); blank_a=row("empty","b","A")
        blank_b=row("empty","c","B"); animal_b=row(label,"d","B")
        old=[animal,blank_a,blank_b,animal_b]
        eligible={("train","empty"):[blank_a,blank_b,row("empty","n","A"),row("empty","z","Z")],
                  ("train",label):[animal,animal_b,row(label,"m","B"),row(label,"w","A")]}
        selected,stats=choose_matches(eligible,[],old,[VISIBLE,"unclear",BLANK,"unclear"])
        self.assertEqual({r["sequence"] for r in selected},{"m","n"})
        self.assertEqual(stats["selected_camera_groups"],2)
