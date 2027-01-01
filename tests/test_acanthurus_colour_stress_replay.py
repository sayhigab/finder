import unittest

import numpy as np
from PIL import Image
from experiments.acanthurus_colour_stress_replay import (
    GAINS, features, normalized_chroma, perturb,
)


class ColourStressTest(unittest.TestCase):
    def test_integer_attenuation_no_overflow_or_clipping(self):
        im=Image.fromarray(np.array([[[255,255,255],[0,0,0],[1,1,1]]],dtype=np.uint8))
        np.testing.assert_array_equal(np.asarray(perturb(im,GAINS['cyan'])),
                                      [[[140,217,255],[0,0,0],[1,1,1]]])
        np.testing.assert_array_equal(np.asarray(perturb(im,GAINS['neutral'])),np.asarray(im))
        with self.assertRaises(ValueError):
            perturb(im,(100,100,101))

    def test_mean_normalization_zero_and_channel_absence(self):
        im=Image.new('RGB',(4,4),(0,0,0))
        hist=normalized_chroma(im)
        self.assertEqual(hist[144],1)
        self.assertEqual(hist.sum(),1)
        for h in features(Image.new('RGB',(4,4),(20,40,0))).values():
            self.assertTrue(np.isfinite(h).all())
            self.assertAlmostEqual(h.sum(),1)

    def test_equal_channel_means_remove_global_colour(self):
        a=Image.new('RGB',(4,4),(20,100,180))
        b=Image.new('RGB',(4,4),(180,100,20))
        np.testing.assert_array_equal(normalized_chroma(a),normalized_chroma(b))
        self.assertFalse(np.array_equal(features(a)['rgb_chromaticity'],features(b)['rgb_chromaticity']))
