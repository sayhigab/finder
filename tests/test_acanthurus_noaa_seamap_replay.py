import unittest
from experiments.acanthurus_noaa_seamap_replay import extract_rows, select_tracks,review_counts


class NOAASeamapReplayTests(unittest.TestCase):
    def test_exact_label_and_track_selection(self):
        raw=b"""#header
10,a.png,1,0,0,30,30,1,-1,ACANTHURUSCOERULEUS-159581,1
10,b.png,2,0,0,40,30,1,-1,ACANTHURUSCOERULEUS-159581,1
10,c.png,3,0,0,40,30,1,-1,ACANTHURUSCOERULEUS-159581,1
11,d.png,1,0,0,90,90,1,-1,ACANTHURUS-125908,1
12,e.png,1,1,2,30,30,1,-1,ACANTHURUSCOERULEUS-159581,1
"""
        n,hits=extract_rows(raw)
        self.assertEqual((n,len(hits)),(5,4))
        rows=select_tracks(hits)
        self.assertEqual([r["name"] for r in rows],["b.png","e.png"])
        self.assertEqual([r["track_rows"] for r in rows],[3,1])

    def test_target_requires_unique_exact_label(self):
        for r in [b"1,a.png,1,0,0,10,10,1,-1,ACANTHURUSCOERULEUS-159581,0.9",
                  b"1,a.png,1,0,0,10,10,1,-1,ACANTHURUSCOERULEUS-159581,1,ACANTHURUS-125908,1",
                  b"1,a.png,1,0,0,10,10,1,-1,ACANTHURUS-125908,1,ACANTHURUSCOERULEUS-159581,1"]:
            with self.subTest(r=r),self.assertRaises(ValueError):
                extract_rows(r)

    def test_review_uncertain_is_not_positive(self):
        a=dict(single_focal_fish="yes",box_whole="uncertain",pose="uncertain",flank="no",
               margin_color="no",clarity="marginal")
        b=dict(a,box_whole="yes",pose="lateral")
        counts=review_counts([{"S01":a},{"S01":b}],["S01"])
        self.assertEqual(counts["box_whole"]["disagreement"],1)
        self.assertEqual(counts["pose"]["lateral"],0)
        self.assertEqual(counts["margin_color"]["no"],1)
