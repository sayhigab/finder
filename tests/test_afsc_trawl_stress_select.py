import importlib.util
from pathlib import Path
import pytest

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


def test_only_explicit_empty_and_unambiguous_fish():
    out = afsc.read_clip(fixture())
    assert [x["frame"] for x in out[1]] == [1]
    assert [x["frame"] for x in out[0]] == [2,31]
    assert [(a["frame"],b["frame"]) for a,b in afsc.eligible_pairs(out[1],out[0])] == [(1,31)]


def test_outside_box_rejected():
    data = fixture()
    data["annotations"][0]["bbox"] = [80,10,2,1]
    with pytest.raises(ValueError,match="geometry"):
        afsc.read_clip(data)


def test_duplicate_frame_rejected():
    data = fixture()
    data["images"][1]["file_name"] = data["images"][0]["file_name"]
    with pytest.raises(ValueError,match="Repeated frame"):
        afsc.read_clip(data)


def test_private_manifest_cannot_go_in_git(tmp_path):
    (tmp_path/".git").mkdir()
    with pytest.raises(ValueError,match="Git"):
        afsc.private_write(tmp_path/"private.json", b"{}")
