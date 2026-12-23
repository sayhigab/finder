import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PIL import Image,ImageDraw
from finder_audit.near_duplicates import perceptual_hash,perceptual_candidates

class PerceptualHashTests(unittest.TestCase):
    def test_resized_image(self):
        im=Image.new("RGB",(180,140),"#777777")
        draw=ImageDraw.Draw(im)
        draw.ellipse((20,30,95,110),fill="#eeeeee")
        draw.rectangle((115,20,155,100),fill="#222222")
        a=perceptual_hash(im)
        b=perceptual_hash(im.resize((90,70),Image.Resampling.LANCZOS))
        self.assertLessEqual((a^b).bit_count(),6)
        self.assertLess(a,2**64)

    def test_constant_determinism(self):
        a=perceptual_hash(Image.new("RGB",(20,30),"gray"))
        b=perceptual_hash(Image.new("RGB",(20,30),"gray"))
        self.assertEqual(a,b)

    def test_secondary_does_not_discard_primary_and_ranks_agreement(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"img.png"
            Image.new("RGB",(10,10),"gray").save(p)
            rows=[SimpleNamespace(path=p,split=x) for x in ("train","train","test")]
            with patch("finder_audit.near_duplicates.difference_hash",side_effect=[0,0,0]),patch("finder_audit.near_duplicates.perceptual_hash",side_effect=[(1<<64)-1,0,0]):
                r=perceptual_candidates(rows,rank_secondary=True)
            self.assertEqual(r["candidate_count"],2)
            self.assertEqual(r["candidates"][0]["first_sample"],2)
            self.assertEqual(r["candidates"][1]["secondary_hamming_distance"],64)

    def test_alternate_primary(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"img.png"
            Image.new("RGB",(10,10),"gray").save(p)
            rows=[SimpleNamespace(path=p,split=x) for x in ("train","test")]
            with patch("finder_audit.near_duplicates.perceptual_hash",return_value=0):
                r=perceptual_candidates(rows,method="phash")
            self.assertEqual(r["algorithm"],"phash64_grayscale")
            self.assertEqual(r["candidate_count"],1)

    def test_bad_method(self):
        with self.assertRaises(ValueError): perceptual_candidates([],method="other")
