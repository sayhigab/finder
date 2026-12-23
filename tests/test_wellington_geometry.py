import copy
import importlib.util
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
from finder_audit.core import Sample

spec=importlib.util.spec_from_file_location("wellington_geometry",
    Path(__file__).resolve().parents[1]/"experiments/wellington_geometry.py")
w=importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


def fixture():
    data={"images":[],"annotations":[],"categories":[{"id":1,"name":"cat"},{"id":3,"name":"hedgehog"}]}
    for loc in range(14):
        for category in (1,3):
            for seq in range(4):
                seq=f"{loc}-{category}-{seq}"
                for frame in range(3):
                    name=f"{seq}-{frame}"
                    data["images"].append({"id":name,"seq_id":seq,"frame_num":frame,
                        "location":str(loc),"file_name":name+".JPG","width":800,"height":600})
                    data["annotations"].append({"image_id":name,"category_id":category})
    return data


class WellingtonTests(unittest.TestCase):
    def test_selection_fixed_and_balanced(self):
        data=fixture()
        a=w.select(data)
        self.assertEqual(len(a),48)
        self.assertEqual(len({x["location"] for x in a}),12)
        self.assertEqual(len({x["sequence"] for x in a}),48)
        self.assertEqual(sum(r["category"]==1 for r in a),24)
        for r in a:
            self.assertTrue(r["id"].endswith("-0"))
        random.Random(8).shuffle(data["images"])
        random.Random(9).shuffle(data["annotations"])
        self.assertEqual(a,w.select(data))

    def test_invalid_event_and_duplicate_ids(self):
        data=fixture()
        first=w.select(data)[0]
        image=next(x for x in data["images"] if x["id"]==first["id"])
        image["location"]="BAD"
        self.assertNotIn(first["sequence"],{r["sequence"] for r in w.select(data)})
        data["images"].append(copy.deepcopy(data["images"][0]))
        with self.assertRaisesRegex(ValueError,"Duplicate source"):
            w.select(data)

    def test_transform_sizes_and_encoding(self):
        im=Image.new("RGB",(100,80))
        cases={name:w.transformed(im,name) for name in w.TRANSFORMS}
        self.assertEqual(cases["half_jpeg25"][0].size,(50,40))
        self.assertEqual(cases["half_jpeg25"][1]["quality"],25)
        self.assertEqual(cases["crop60"][0].size,(60,48))
        self.assertGreater(cases["rotate30"][0].width,100)
        self.assertEqual(cases["crop50_rotate25_half_jpeg40"][1]["quality"],40)
        self.assertEqual(im.size,(100,80))

    def test_exact_pixel_overlap_counts_all_pairs(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"same.png"
            other=Path(root)/"different.png"
            Image.new("RGB",(10,10),"black").save(path)
            Image.new("RGB",(10,10),"red").save(other)
            a,b=SimpleNamespace(path=path),SimpleNamespace(path=other)
            self.assertEqual(w.exact_pixel_overlap([a,a],[a,b]),
                             {"cross_partition_exact_pixel_pairs":2,"cross_partition_shared_pixel_hashes":1})

    def test_other_source_stratification(self):
        refs=[Sample(Path("a"),"source","train","same","a",(0,0,10,10)),
              Sample(Path("b"),"source","train","same","b",(0,0,10,10)),
              Sample(Path("c"),"source","train","other","c",(0,0,10,10))]
        queries=[Sample(Path("d"),"source","test","same","a",(0,0,10,10)),
                 Sample(Path("e"),"source","test","other","c",(0,0,10,10))]
        result={"search_complete":True,"candidate_count":3,"candidates":[
            {"first_sample":1,"second_sample":4},{"first_sample":2,"second_sample":4},
            {"first_sample":1,"second_sample":5}]}
        with patch.object(w,"TRANSFORMS",("crop60",)),patch.object(w,"geometric_candidates",return_value=result),patch.object(w,"perceptual_candidates",return_value=result):
            methods,review=w.evaluate(refs,queries,[1,3],["crop60","crop60"])
        # The full challenge always has every transform represented. For
        # this small fixture the helper should retain correct counts.
        self.assertEqual(methods["geometry"]["known_copy_matches"],1)
        self.assertEqual(methods["geometry"]["other_source_within_location"],{"hits":1,"pairs":1})
        self.assertEqual(methods["geometry"]["other_source_across_location"],{"hits":1,"pairs":3})
        self.assertEqual(len(review),2)
