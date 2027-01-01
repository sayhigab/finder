import unittest
from fractions import Fraction
from finder_audit.video_frame_preflight import event_review_indices, parse_framehash, sample_at, summarize

class VideoFramePreflightTests(unittest.TestCase):
    def test_source_counts_and_no_frame_independence(self):
        records=[(0,'a'*64),(1,'b'*64),(3,'b'*64),(5,'c'*64)]
        hashes=[(0,0),(0,1),(2,0),((1<<64)-1,(1<<64)-1)]
        got=summarize(records,Fraction(1,2),hashes)
        self.assertEqual(got['all_decoded']['decoded_exact_distinct'],3)
        self.assertEqual(got['all_decoded']['perceptual_candidate_pairs']['either'],3)
        self.assertEqual(got['all_decoded']['source_clip_groups'],1)
        self.assertEqual(got['adjacent_candidate_pairs']['both'],2)
        self.assertEqual(sample_at(records,Fraction(1,2),[0,1,2,3]),[0,2,3])
        with self.assertRaises(ValueError): summarize(records,Fraction(1,2),hashes[:-1])

    def test_pts_validation(self):
        raw='#tb 0: 1/30\n0,0,0,1,100,'+'a'*64+'\n0,2,2,1,100,'+'b'*64
        self.assertEqual(parse_framehash(raw)[0],Fraction(1,30))
        with self.assertRaises(ValueError):parse_framehash(raw+'\n0,1,1,1,100,'+'c'*64)

    def test_event_codes_are_frames_not_decimal_seconds(self):
        pts = list(range(480))
        got = event_review_indices(pts, Fraction(1,30), 30,
                                   "08:00", "08:04", [-60,-15,0,15,60], "01:00")
        self.assertEqual(got, {"document_index":30, "event_start_index":240,
                              "event_end_index_inclusive":244,
                              "review_indices":[180,225,240,255,300],
                              "samples_within_event":1})
        other = event_review_indices([512*i for i in pts], Fraction(1,15360), 30,
                                     "08:00", "08:08", [0,8,9], "01:00")
        self.assertEqual(other["samples_within_event"],2)
        self.assertEqual(other["event_end_index_inclusive"],248)

    def test_event_review_does_not_snap_or_mix_document_frame(self):
        pts = list(range(480))
        def call(**changes):
            args=dict(pts=pts,timebase=Fraction(1,30),fps=30,start="08:00",
                      end="08:04",offsets=[-60,0,60],document="01:00")
            return event_review_indices(**(args|changes))
        for changes in ({"end":"08.04"},{"end":"08:30"},{"end":"07:29"},
                        {"end":"16:00"},{"document":"08:04"},{"document":"06:00"},
                        {"offsets":[0,0]},{"offsets":[0,-1]},{"offsets":[-1,1]},
                        {"offsets":[-241,0]},{"offsets":[0,240]},
                        {"offsets":[False,0]},{"fps":29.97},{"fps":True},
                        {"pts":pts[1:]},{"pts":pts[:240]+pts[241:]},
                        {"pts":pts[:240]+[239]+pts[241:]},
                        {"timebase":Fraction(1,29)}):
            with self.subTest(changes=str(changes)[:100]), self.assertRaises(ValueError):
                call(**changes)
