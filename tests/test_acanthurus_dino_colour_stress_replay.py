import unittest
import numpy as np
from PIL import Image
from experiments.acanthurus_dino_colour_stress_replay import preprocess


class DinoColourPreprocessTest(unittest.TestCase):
    def test_neutral_and_zero_rgb(self):
        img=Image.new('RGB',(4,4),(0,0,0))
        self.assertEqual(preprocess(img,'channel_mean_balance').tobytes(),img.tobytes())
        with self.assertRaises(ValueError):
            preprocess(img,'unknown')

    def test_uniform_colours_collapse_under_balancing(self):
        a=Image.new('RGB',(4,4),(20,100,180))
        b=Image.new('RGB',(4,4),(180,100,20))
        self.assertEqual(preprocess(a,'channel_mean_balance').tobytes(),preprocess(b,'channel_mean_balance').tobytes())
        gray=np.asarray(preprocess(a,'grayscale'))
        self.assertTrue(np.array_equal(gray[:,:,0],gray[:,:,1]))

    def test_missing_channel_and_clip(self):
        a=Image.fromarray(np.array([[[255,1,0],[0,1,0]]],dtype=np.uint8))
        b=np.asarray(preprocess(a,'channel_mean_balance'))
        self.assertEqual(b[:,:,2].max(),0)
        self.assertEqual(b.dtype,np.uint8)
