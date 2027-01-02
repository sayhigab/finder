import unittest
from unittest.mock import patch
from types import SimpleNamespace

try:
    from experiments.documentary_montage_transfer import layout, screen
except ImportError:
    layout = screen = None


@unittest.skipIf(screen is None, "optional OpenCV/SciPy montage dependencies unavailable")
class DocumentaryTransferTests(unittest.TestCase):
    def test_rectangular_order_handles_staggered_rows(self):
        # Center of right fish is higher than the second left row: a global
        # y-sort is not a reliable panel order. The declared layout is 2x2.
        boxes = [
            [.55,.36,.9,.48], [.05,.39,.45,.65],
            [.55,.08,.9,.18], [.05,.12,.45,.30],
        ]
        self.assertEqual(layout.rectangular_column_order(boxes, 2, 2),
                         {3:"A",2:"B",1:"C",0:"D"})

    def test_rectangular_order_rejects_unbalanced_and_invalid(self):
        boxes = [[.05,.05,.2,.2], [.10,.25,.4,.4],
                 [.20,.5,.45,.7], [.6,.05,.8,.2]]
        self.assertEqual(layout.rectangular_column_order(boxes, 2, 2), {})
        self.assertEqual(layout.rectangular_column_order(boxes, 0, 2), {})
        self.assertEqual(layout.rectangular_column_order([[.8,.1,.2,.5]], 1, 1), {})
        self.assertEqual(layout.rectangular_column_order([[.05,.05,.2,.2]], 1, 2), {})

    def test_duplicate_ocr_and_distance_do_not_assign(self):
        boxes = [[.05,.10,.4,.30], [.6,.1,.95,.3]]
        duplicate = {"a":[(.05,.30,.07,.33),(.06,.3,.08,.32)]}
        self.assertEqual(layout.assign_bottom_left(duplicate, boxes), {})
        far = {"a":[(.05,.7,.07,.74)]}
        self.assertEqual(layout.assign_bottom_left(far, boxes), {})
        near = {"b":[(.6,.30,.62,.33)]}
        self.assertEqual(layout.assign_bottom_left(near, boxes), {1:"B"})

    def test_two_signals_never_fall_back(self):
        self.assertEqual(layout.agreed_labels({0:"A",1:"B",2:"C"},
                                             {0:"A",1:"C"}), {0:"A"})
        self.assertEqual(layout.agreed_labels({0:"A"}, {}), {})
        self.assertEqual(layout.agreed_labels({}, {0:"A"}), {})

    @patch("experiments.documentary_montage_transfer.screen.subprocess.run")
    def test_bad_caption_abstains(self, run):
        run.return_value = SimpleNamespace(stdout=b"Figure 2. Some species collected (a) Fish name, MZUEL 123, 157.52 mm SL.")
        with self.assertRaisesRegex(ValueError, "Caption does not match"):
            screen.caption_counts(b"")
