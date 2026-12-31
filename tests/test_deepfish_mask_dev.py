"""Synthetic geometry and grouping tests for mask coverage controls."""
import io
import hashlib
import json
from pathlib import Path
import tempfile
import zipfile
import unittest

import numpy as np
from PIL import Image
from experiments import deepfish_mask_dev as d


def png(im):
    buffer = io.BytesIO()
    im.save(buffer,format="PNG")
    return buffer.getvalue()


class DeepFishMaskTest(unittest.TestCase):
    def test_prefix_is_habitat_specific(self):
        self.assertEqual(d.group("12","12_fish_2_f00001"),("12","12_fish_2"))
        self.assertNotEqual(d.group("12","a_f00001"),d.group("13","a_f00001"))
        with self.assertRaises(ValueError):
            d.group("12","a_b")

    def test_foreground_coverage_uses_pixel_centers(self):
        mask = np.zeros((4,4),dtype=bool)
        mask[1,1] = mask[2,2] = True
        self.assertEqual(d.coverage(d.focal.WHOLE,mask),(.25,1.,1.))
        self.assertEqual(d.coverage((250,250,500,500),mask),(.25,.5,.0625))
        self.assertEqual(d.coverage(None,mask),(0.,0.,0.))
        with self.assertRaises(ValueError):
            d.coverage(d.focal.WHOLE,np.zeros((4,4),dtype=bool))

    def test_decode_checks_binary_shape_and_presence(self):
        image = png(Image.new("RGB",(4,4)))
        positive = Image.new("L",(4,4));positive.putpixel((1,1),255)
        _, foreground = d.decode_pair(image,png(positive),"valid")
        self.assertEqual(int(foreground.sum()),1)
        for bad,label in [(positive,"empty"),(Image.new("L",(4,4),1),"valid"),
                          (Image.new("L",(3,4)),"empty"),(Image.new("L",(4,4)),"valid")]:
            with self.assertRaises(ValueError):
                d.decode_pair(image,png(bad),label)

    def test_summary_distinguishes_coverage_and_iou(self):
        result = d.summarize([(.1,1.,1.),(.6,.4,.1)])
        self.assertEqual(result["iou_at_least_0_5"],1)
        self.assertEqual(result["foreground_coverage_at_least_0_9"],1)
        self.assertAlmostEqual(result["mean_foreground_coverage"],.7)

    def test_private_snapshot_is_exclusive_and_hashes_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp)/"snapshot.zip"
            d.write_private_snapshot(destination,[("private",{"classes":"valid"},b"image",b"mask")],{"valid":1})
            self.assertEqual(destination.stat().st_mode & 0o777,0o600)
            with zipfile.ZipFile(destination) as archive:
                manifest=json.loads(archive.read("manifest.json"))
                row=manifest["records"][0]
                self.assertEqual(row["image_sha256"],hashlib.sha256(archive.read(row["image"])).hexdigest())
            with self.assertRaises(FileExistsError):
                d.write_private_snapshot(destination,[],{})
            root=Path(tmp)/"public"
            root.mkdir(mode=0o755)
            with self.assertRaises(ValueError):
                d.write_private_snapshot(root/"snapshot.zip",[],{})
