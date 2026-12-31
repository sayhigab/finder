"""Synthetic checks for copy methods; no private assets required."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import numpy as np
from PIL import Image

SPEC = importlib.util.spec_from_file_location(
    "fish_geometry_copy_compare", Path(__file__).resolve().parents[1] /
    "experiments" / "fish_geometry_copy_compare.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def row(token, sha, url, group=None, state="verified_declared", license="CC-BY-4.0"):
    return {"record_id": token, "sha256": sha, "asset_url": url,
            "duplicate_group": group, "rights_state": state, "license": license}


class FishCopyStudyTest(unittest.TestCase):
    def test_transitive_hold_links_and_nonpermissive_rights(self):
        rows = [
            row("a", "1", "u1"),
            row("b", "1", "u2"),
            row("c", "3", "u2", "group"),
            row("d", "4", "u4", "group"),
            row("e", "5", "u5"),
            row("f", "6", "u6", state="conflict"),
            row("g", "7", "u7", license="CC-BY-NC-4.0"),
        ]
        allowed, excluded = study.allowed_rows(rows, {"a"})
        self.assertEqual(excluded, 4)
        self.assertEqual([r["record_id"] for r in allowed], ["e"])

    def test_fixed_transforms_and_no_mutation(self):
        image = Image.new("RGB", (200, 100), "red")
        image.putpixel((1, 1), (0, 0, 255))
        original = image.tobytes()
        self.assertEqual(study.artificial_copy(image, "crop_offcenter").size, (140, 70))
        self.assertEqual(study.artificial_copy(image, "rotate90").size, (100, 200))
        self.assertEqual(study.artificial_copy(image, "mirror").getpixel((198, 1)),
                         (0, 0, 255))
        self.assertEqual(study.artificial_copy(image, "crop_rotate_jpeg").size, (70, 140))
        self.assertEqual(image.tobytes(), original)
        with self.assertRaises(ValueError):
            study.artificial_copy(image, "tuned")

    def test_hash_expansion_never_drops_plain_hit(self):
        a = [(0, 0)] * 6
        b = [(1, 2)] * 6
        self.assertEqual(study.hash_candidates(a, b), (True, True))
        c = [(2**64-1, 2**64-1)] + [(0, 0)] * 5
        self.assertEqual(study.hash_candidates(a, c), (False, True))
        self.assertEqual(study.hash_candidates(c, a), (False, True))
        self.assertEqual(study.hash_candidates(a, [(2**64-1, 2**64-1)]*6),
                         (False, False))

    def test_geometry_reuses_fixed_methods_when_available(self):
        try:
            cv2 = study.g._opencv()
        except RuntimeError:
            self.skipTest("geometry extra not installed")
        # A synthetic textured raster; neither species nor real source data.
        pixels = np.random.default_rng(517).integers(0, 256, (250, 400, 3), dtype=np.uint8)
        im = Image.fromarray(pixels)
        detector = cv2.SIFT_create(nfeatures=study.g.KEYPOINT_LIMIT)
        matcher = cv2.BFMatcher(cv2.NORM_L2)
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            a = study.descriptors(im, p, cv2, detector)
            b = study.descriptors(study.artificial_copy(im, "rotate90"), p, cv2, detector)
            result = study.compare(a, b, cv2, matcher)
            self.assertTrue(result["hash_transform"])
            self.assertTrue(result["sift"])
            self.assertTrue(result["sift_with_mirror"])
            self.assertEqual(list(p.iterdir()), [])
            c = study.descriptors(study.artificial_copy(im, "mirror"), p, cv2, detector)
            self.assertTrue(study.compare(a, c, cv2, matcher)["sift_with_mirror"])


if __name__ == "__main__":
    unittest.main()
