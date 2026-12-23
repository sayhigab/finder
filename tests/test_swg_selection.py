import copy
import importlib.util
import random
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location(
    "swg_selection", Path(__file__).resolve().parents[1] / "experiments/swg_selection.py")
swg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(swg)


def fixture():
    data = {"categories": [{"id": i, "name": name} for i, name in
                           {**swg.LABELS, 0: "empty", 99: "human"}.items()],
            "images": [], "annotations": []}
    for group in range(18):
        for label in swg.LABELS:
            for index in range(8):
                uid = f"{group}_{label}_{index}"
                data["images"].append({"id": uid, "location": str(group),
                                      "seq_id": uid, "corrupt": False,
                                      "width": 100, "height": 100,
                                      "file_name": f"public/lao/{uid}.jpg"})
                data["annotations"].append({"image_id": uid, "category_id": label,
                                            "sequence_level_annotation": False,
                                            "bbox": [0, 0, 30, 30]})
    return data


class SWGSelectionTests(unittest.TestCase):
    def test_deterministic_and_balanced(self):
        data = fixture()
        rows = swg.select(data)
        self.assertEqual(swg.summary(rows)["role_counts"],
                         {"train": 108, "seen_test": 36, "heldout_test": 144})
        self.assertEqual(len({r["sequence"] for r in rows}), 288)
        train = {r["group"] for r in rows if r["role"] == "train"}
        seen = {r["group"] for r in rows if r["role"] == "seen_test"}
        heldout = {r["group"] for r in rows if r["role"] == "heldout_test"}
        self.assertEqual(train, seen)
        self.assertFalse(train & heldout)
        self.assertEqual(len(heldout), 9)
        rng = random.Random(99)
        rng.shuffle(data["images"])
        rng.shuffle(data["annotations"])
        self.assertEqual(rows, swg.select(data))

    def test_neutral_frame_does_not_disqualify_but_human_does(self):
        data = fixture()
        additional = copy.deepcopy(data["images"][0])
        additional.update(id="extra", file_name="public/lao/extra.jpg")
        data["images"].append(additional)
        ann = {"image_id": "extra", "category_id": 0}
        data["annotations"].append(ann)
        self.assertEqual(len(swg.select(data)), 288)
        ann["category_id"] = 99
        with self.assertRaisesRegex(ValueError, "eligible locations"):
            swg.select(data)

    def test_bad_boxes_and_unsafe_paths_fail_support(self):
        for box in ([0, 0, 20, 50], [0, 0, float("nan"), 50],
                    [90, 0, 30, 50], [0, 0, 30]):
            data = fixture()
            data["annotations"][0]["bbox"] = box
            with self.assertRaises(ValueError):
                swg.select(data)
        data = fixture()
        data["images"][0]["file_name"] = "public/lao/../other.jpg"
        with self.assertRaises(ValueError):
            swg.select(data)

    def test_cross_location_sequence_and_non_image_label_rejected(self):
        data = fixture()
        data["images"][-1]["seq_id"] = data["images"][0]["seq_id"]
        with self.assertRaises(ValueError):
            swg.select(data)
        data = fixture()
        data["annotations"][0]["sequence_level_annotation"] = True
        with self.assertRaises(ValueError):
            swg.select(data)

    def test_multiple_boxes_in_frame_rejected(self):
        data = fixture()
        data["annotations"].append(copy.deepcopy(data["annotations"][0]))
        with self.assertRaises(ValueError):
            swg.select(data)

    def test_corrupt_or_missing_sequence_rejected(self):
        for update in ({"corrupt": True}, {"seq_id": None}):
            data = fixture()
            data["images"][0].update(update)
            with self.assertRaises(ValueError):
                swg.select(data)
