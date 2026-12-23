import unittest

from finder_audit.paired_control import matched_control


def pred(correct, p=None, other="b"):
    out = {"label": "a" if correct else "b"}
    if p is not None:
        out["class_probabilities"] = {"a": p, other: 1-p}
    return out


def row(group, original=True, foreground=False, control=True, scores=True):
    predictions = {"original": pred(original, .9 if scores else None),
                   "foreground_masked": pred(foreground, .2 if scores else None)}
    if control is not None:
        predictions["random_background_masked"] = pred(control, .8 if scores else None)
    return {"group": group, "label": "a", "predictions": predictions}


class PairedControlTests(unittest.TestCase):
    def test_shared_subset_and_contrast_sign(self):
        rows = [row("cam"), row("cam", original=False, foreground=True, control=False),
                row("other", control=None)]
        result = matched_control(rows)
        self.assertEqual((result["total_n"], result["n"], result["missing_control_n"]), (3, 2, 1))
        self.assertEqual(result["original_accuracy"], .5)
        self.assertEqual(result["foreground_accuracy"], .5)
        self.assertEqual(result["control_accuracy"], .5)
        self.assertEqual(result["accuracy_contrast"], 0)
        one = matched_control(rows[:1])
        self.assertEqual(one["accuracy_contrast"], 1)
        self.assertEqual(one["foreground_drop"], 1)
        self.assertEqual(one["control_drop"], 0)
        self.assertEqual(matched_control(rows[1:2])["accuracy_contrast"], -1)

    def test_no_control_is_null_not_zero(self):
        result = matched_control([row("cam", control=None)])
        self.assertEqual(result["n"], 0)
        self.assertEqual(result["missing_control_n"], 1)
        self.assertIsNone(result["accuracy_contrast"])
        self.assertIsNone(result["fixed_true_class"]["contrast"])
        self.assertIsNone(result["camera_cluster"]["equal_camera_contrast"])

    def test_score_support_requires_compatible_all_three_mappings(self):
        a = row("cam")
        b = row("cam", scores=False)
        c = row("cam")
        c["predictions"]["random_background_masked"] = pred(True, .8, "c")
        result = matched_control([a, b, c])
        self.assertEqual(result["n"], 3)
        score = result["fixed_true_class"]
        self.assertEqual(score["n"], 1)
        self.assertAlmostEqual(score["foreground_drop"], .7)
        self.assertAlmostEqual(score["control_drop"], .1)
        self.assertAlmostEqual(score["contrast"], .6)

    def test_equal_camera_weight_and_descriptive_interval(self):
        rows = [row("large") for _ in range(99)] + [row("small", foreground=True, control=False)]
        result = matched_control(rows)
        self.assertEqual(result["accuracy_contrast"], .98)
        self.assertEqual(result["camera_cluster"]["equal_camera_contrast"], 0)
        self.assertEqual(result["camera_cluster"]["n_groups"], 2)
        self.assertIsNone(result["camera_cluster"]["bootstrap_95"])
        rows += [row(str(i)) for i in range(3)]
        first = matched_control(rows, 3)
        self.assertEqual(first, matched_control(rows, 3))
        lo, hi = first["camera_cluster"]["bootstrap_95"]
        self.assertLessEqual(lo, first["camera_cluster"]["equal_camera_contrast"])
        self.assertGreaterEqual(hi, first["camera_cluster"]["equal_camera_contrast"])
