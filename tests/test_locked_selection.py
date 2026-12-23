import importlib.util
import unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location("locked_selection",Path(__file__).resolve().parents[1]/"experiments/locked_selection.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class LockedSelectionTests(unittest.TestCase):
    def fixture(self):
        images=[];annotations=[]
        for group in ("train_a","val_a","33","sparse"):
            for label in (1,3):
                n=1 if group=="sparse" else 3
                for i in range(n):
                    id=f"{group}_{label}_{i}"
                    images.append({"id":id,"file_name":id+".jpg","location":group,"seq_id":id,
                                   "width":100,"height":100})
                    annotations.append({"image_id":id,"bbox":[0,0,50,50],"category_id":label})
        data={"images":images,"annotations":annotations}
        splits={"train":["train_a","33","sparse"],"val":["val_a"]}
        return data,splits

    def test_deterministic_excludes_prior_and_sparse(self):
        data,splits=self.fixture()
        rows,counts=module.select(data,splits,quota=3,train_quota=2)
        self.assertEqual(rows,module.select(data,splits,quota=3,train_quota=2)[0])
        self.assertEqual({r["group"] for r in rows},{"train_a","val_a"})
        self.assertEqual(len(rows),12)
        self.assertEqual(len({r["sequence"] for r in rows}),12)
        self.assertEqual(counts["train"]["ineligible"],1)
        self.assertEqual(sum(r["role"]=="train" for r in rows),4)
        self.assertEqual(sum(r["role"]=="seen_test" for r in rows),2)
        self.assertEqual(sum(r["role"]=="heldout_test" for r in rows),6)

    def test_overlap_rejected(self):
        data,splits=self.fixture()
        splits["val"].append("train_a")
        with self.assertRaisesRegex(ValueError,"overlap"):
            module.select(data,splits,quota=3,train_quota=2)

    def test_global_sequence_collision_blocks(self):
        data,splits=self.fixture()
        a=next(i for i in data["images"] if i["id"]=="train_a_1_0")
        b=next(i for i in data["images"] if i["id"]=="val_a_1_0")
        b["seq_id"]=a["seq_id"]
        with self.assertRaisesRegex(ValueError,"quota infeasible"):
            module.select(data,splits,quota=3,train_quota=2)
