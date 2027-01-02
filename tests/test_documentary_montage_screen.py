"""Regression checks for the optional documentary montage experiment."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

try:
    from experiments.documentary_montage import screen
except ImportError:
    screen = None


@unittest.skipIf(screen is None, "optional OpenCV/SciPy montage dependencies unavailable")
class DocumentaryMontageTests(unittest.TestCase):
    def test_pin_before_decode(self):
        with TemporaryDirectory() as root:
            p = Path(root) / "photo.jpg"
            p.write_bytes(b"original")
            self.assertEqual(screen.pinned_read(p, 8, sha256(b"original").hexdigest()), b"original")
            for size, digest in [(7, sha256(b"original").hexdigest()), (8, "0" * 64)]:
                with self.assertRaises(ValueError):
                    screen.pinned_read(p, size, digest)

    def test_iou_and_wrong_letter_are_separate(self):
        reference = [[0, 0, .4, .4], [.5, .5, 1, 1]]
        boxes = list(reversed(reference))
        correct = screen.score(reference, boxes, {0: "B", 1: "A"})
        wrong = screen.score(reference, boxes, {0: "A"})
        self.assertEqual(correct["body_and_letter"], 2)
        self.assertEqual(wrong["body_iou_ge_80"], 2)
        self.assertEqual(wrong["wrong_letter_body_iou_ge_80"], 1)
        self.assertEqual(wrong["unlabelled_body_iou_ge_80"], 1)
        self.assertEqual(wrong["body_and_letter"], 0)

    def test_duplicate_ocr_labels_fail_closed(self):
        def item(label, confidence, box):
            return {"text": [(label, confidence)], "box": box}
        entries = [
            item("A", 95, [.0, .0, .03, .03]),
            item("A", 95, [.1, .0, .13, .03]),
            item("B", 10, [.5, .5, .53, .53]),
        ]
        with patch.object(screen, "letter_candidates", return_value=entries):
            self.assertEqual(screen.assign_ocr(None, [[0, 0, .4, .4], [.5,.5,1,1]], 2), {})

    def test_unambiguous_label_geometry(self):
        entries = [{"text": [("B", 90)], "box": [.5,.5,.53,.53]},
                   {"text": [("A", 90)], "box": [0,0,.03,.03]}]
        boxes = [[.5,.53,1,1], [0,.03,.4,.4]]
        with patch.object(screen, "letter_candidates", return_value=entries):
            self.assertEqual(screen.assign_ocr(None, boxes, 2), {0:"B", 1:"A"})
