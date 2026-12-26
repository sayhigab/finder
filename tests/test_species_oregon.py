import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_oregon_selection import candidates,choose,safe_path


class OregonSelectionTests(unittest.TestCase):
    def fixture(self):
        cats=[{"id":0,"name":"empty"},{"id":1,"name":"douglas squirrel"},{"id":2,"name":"black-tailed deer"}]
        images=[];annotations=[]
        for n,cat,loc in [(1,1,"a"),(2,1,"a"),(3,1,"b"),(4,2,"b"),(5,2,"c"),(6,0,"d")]:
            images.append(dict(id=str(n),location=loc,file_name=f"source/{n}.JPG",width=200,height=100,split="test",sequence_level_annotation=False))
            ann=dict(image_id=str(n),category_id=cat)
            if cat:
                ann["bbox"]=[0,0,30,30]
            annotations.append(ann)
        return dict(categories=cats,images=images,annotations=annotations)

    def test_path_validation(self):
        for name in ("../a.jpg","/a.jpg","a//b.jpg","a/../b.jpg","a\\b.jpg","a.jpg?x=1","photo.txt"):
            self.assertFalse(safe_path(name),name)
        self.assertTrue(safe_path("nested dir/a.JPG"))

    def test_one_per_location_and_determinism(self):
        data=self.fixture()
        a,support=choose(data)
        self.assertEqual(a,choose(data)[0])
        self.assertEqual(len(a),4)
        self.assertEqual(len({r["location"] for r in a}),4)
        self.assertEqual(support["douglas squirrel"],3)
        self.assertEqual(support["black-tailed deer"],2)

    def test_exclusion_invalid_multiple_sequence(self):
        data=self.fixture()
        data["images"][0]["sequence_level_annotation"]=True
        data["annotations"][1]["bbox"]=[195,90,20,20]
        data["annotations"].append(dict(image_id="3",category_id=1,bbox=[1,1,2,2]))
        self.assertEqual(candidates(data).get("douglas squirrel",[]),[])

    def test_duplicate_id_rejected(self):
        data=self.fixture()
        data["images"].append(data["images"][0].copy())
        with self.assertRaises(ValueError):
            candidates(data)

    def test_metric_support(self):
        from species_oregon_eval import metrics
        self.assertEqual(metrics([],[],[])["n"],0)
        import json
        import numpy as np
        result=metrics([[0,0,1,1],[0,0,.5,.5]],[np.array([0,0,1,1]),np.array([.5,.5,1,1])],["a","b"])
        json.dumps(result,allow_nan=False)
        self.assertEqual(result["iou_gte_half"],1)
        self.assertEqual(result["true_center_inside"],1)
        self.assertEqual(result["mean"],.5)


if __name__=="__main__":
    unittest.main()
