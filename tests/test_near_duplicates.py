import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw
from finder_audit.near_duplicates import difference_hash, perceptual_candidates, _chunks

class NearDuplicateTests(unittest.TestCase):
    def test_resized_jpeg_near_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            base=Image.new("RGB",(180,140),"#777777")
            draw=ImageDraw.Draw(base)
            draw.ellipse((20,30,95,110),fill="#eeeeee")
            draw.rectangle((115,20,155,100),fill="#222222")
            a,b=Path(d)/"a.png",Path(d)/"b.jpg"
            base.save(a)
            base.resize((90,70),Image.Resampling.LANCZOS).save(b,quality=75)
            self.assertNotEqual(a.read_bytes(),b.read_bytes())
            r=perceptual_candidates([SimpleNamespace(path=a,split="train"),SimpleNamespace(path=b,split="test")])
            self.assertTrue(r["search_complete"])
            self.assertEqual(r["candidate_count"],1)
            self.assertEqual(r["candidates"][0]["first_sample"],1)
            self.assertEqual(r["candidates"][0]["second_sample"],2)

    def test_budget_and_same_split(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"flat.png"
            Image.new("RGB",(20,20),"gray").save(p)
            samples=[SimpleNamespace(path=p,split="train") for _ in range(3)]+[SimpleNamespace(path=p,split="test")]
            self.assertEqual(perceptual_candidates(samples[:3])["candidate_count"],0)
            r=perceptual_candidates(samples,max_matches=1)
            self.assertFalse(r["search_complete"])
            self.assertEqual(r["stop_reason"],"match_budget")
            self.assertEqual(r["candidate_count"],1)

    def test_exact_index_guarantee(self):
        rng=random.Random(7)
        for threshold in range(9):
            for _ in range(100):
                a=rng.getrandbits(64)
                b=a
                for bit in rng.sample(range(64),threshold):
                    b ^= 1 << bit
                self.assertTrue(set(_chunks(a,threshold+1)) & set(_chunks(b,threshold+1)))

    def test_compare_to_brute_force(self):
        rng=random.Random(42)
        values=[rng.getrandbits(64) for _ in range(35)]
        values += [values[i]^(1<<(i%64)) for i in range(12)]
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.png"
            Image.new("RGB",(10,10),"gray").save(p)
            samples=[SimpleNamespace(path=p,split="train" if i%2==0 else "test") for i in range(len(values))]
            with patch("finder_audit.near_duplicates.difference_hash",side_effect=values):
                got=perceptual_candidates(samples,threshold=3)
            expected={(i+1,j+1,(values[i]^values[j]).bit_count()) for i in range(len(values))
                      for j in range(i+1,len(values)) if samples[i].split!=samples[j].split
                      and (values[i]^values[j]).bit_count()<=3}
            actual={(x["first_sample"],x["second_sample"],x["hamming_distance"]) for x in got["candidates"]}
            self.assertTrue(got["search_complete"])
            self.assertEqual(actual,expected)

    def test_comparison_limit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"a.png"
            Image.new("RGB",(10,10),"gray").save(p)
            samples=[SimpleNamespace(path=p,split=s) for s in ("train","train","test")]
            with patch("finder_audit.near_duplicates.difference_hash",side_effect=[0,1,2]):
                r=perceptual_candidates(samples,threshold=6,max_comparisons=1)
            self.assertFalse(r["search_complete"])
            self.assertEqual(r["stop_reason"],"comparison_budget")

    def test_invalid_thresholds(self):
        for value in (-1,9,1.5):
            with self.assertRaises(ValueError):
                perceptual_candidates([],threshold=value)

if __name__=="__main__": unittest.main()
