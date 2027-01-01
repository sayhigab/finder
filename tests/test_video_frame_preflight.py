import unittest
from fractions import Fraction
from finder_audit.video_frame_preflight import parse_framehash, sample_at, summarize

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
