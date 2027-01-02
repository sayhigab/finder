import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location("afsc", Path(__file__).parents[1] / "experiments/afsc_trawl_stress_select.py")
afsc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(afsc)


def fixture():
    return {"categories":[{"id":1,"name":"Pollock"},{"id":2,"name":"Other"}],
            "images":[{"id":i,"file_name":f"frame_{i:06d}.PNG","width":80,"height":60,
                       "cvat_tags":tags} for i,tags in [(1,[]),(2,["No Fish"]),(31,["No Fish"]),
                       (32,["No Fish","Fish Low"]),(33,[]),(34,["No Fish"]),(35,[])]],
            "annotations":[{"id":1,"image_id":1,"category_id":1,"bbox":[2,3,5,6]},
                           {"id":2,"image_id":33,"category_id":2,"bbox":[2,3,5,6]},
                           {"id":3,"image_id":34,"category_id":1,"bbox":[2,3,5,6]},
                           {"id":4,"image_id":35,"category_id":1,"bbox":[2,3,5,6]},
                           {"id":5,"image_id":35,"category_id":2,"bbox":[2,3,5,6]}]}


class SelectionTests(unittest.TestCase):
    def test_only_explicit_empty_and_unambiguous_fish(self):
        out = afsc.read_clip(fixture())
        self.assertEqual([x["frame"] for x in out[1]], [1])
        self.assertEqual([x["frame"] for x in out[0]], [2,31])
        self.assertEqual([(a["frame"],b["frame"]) for a,b in afsc.eligible_pairs(out[1],out[0])], [(1,31)])

    def test_outside_box_rejected(self):
        data = fixture()
        data["annotations"][0]["bbox"] = [80,10,2,1]
        with self.assertRaisesRegex(ValueError,"geometry"):
            afsc.read_clip(data)

    def test_duplicate_frame_rejected(self):
        data = fixture()
        data["images"][1]["file_name"] = data["images"][0]["file_name"]
        with self.assertRaisesRegex(ValueError,"Repeated frame"):
            afsc.read_clip(data)

    def test_private_manifest_cannot_go_in_git(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/".git").mkdir()
            with self.assertRaisesRegex(ValueError,"Git"):
                afsc.private_write(root/"private.json", b"{}")
