"""Synthetic controls for fixed color perturbations and grouped comparisons."""
import unittest
import numpy as np
from PIL import Image
from experiments import source_photo_color_stress as a


class ColorStressTest(unittest.TestCase):
    def test_fixed_rgb_gain_and_grayscale(self):
        im=Image.new("RGB",(2,1),(100,200,50))
        self.assertEqual(a.transform(im,"dim_all_65pct").getpixel((0,0)),(65,130,33))
        self.assertEqual(a.transform(im,"red55_green85_blue100").getpixel((0,0)),(55,170,50))
        gray=a.transform(im,"grayscale").getpixel((0,0))
        self.assertEqual(len(set(gray)),1)
        self.assertEqual(im.getpixel((0,0)),(100,200,50))
        with self.assertRaises(a.h.NasoFieldError):
            a.transform(im,"fitted")

    def test_scoring_keeps_group_exclusion_and_same_query_denominator(self):
        rows=[{"taxon":{"name":"A"},"sha256":"0"*64},
              {"taxon":{"name":"A"},"sha256":"1"*64},
              {"taxon":{"name":"B"},"sha256":"2"*64}]
        x=np.array([1.,0.]); y=np.array([0.,1.])
        def feat(z):
            return {view:{m:z for m in a.METHODS} for view in ("whole","crop")}
        refs={0:feat(x),1:feat(x),2:feat(y)}
        queries={cond:{0:feat(x if cond=="original" else y)} for cond in a.CONDITIONS}
        result=a.score(rows,[(0,[1,2])],refs,queries)["whole"]["dinov2_rgb"]
        self.assertEqual(result["original"]["nominal_matches"],1)
        self.assertEqual(result["grayscale"]["nominal_matches"],0)
        self.assertEqual(result["grayscale"]["top_nominal_same_as_original"],0)
        self.assertEqual(result["grayscale"]["queries"],1)
        self.assertEqual(result["grayscale"]["mean_same_image_feature_similarity"],0.)

import copy
from unittest.mock import patch
import test_source_photo_color_profile_audit as fixtures


class GalleryGateTest(unittest.TestCase):
    setUp=fixtures.CLIColorProfileTest.setUp
    put=fixtures.CLIColorProfileTest.put
    jsonfile=fixtures.CLIColorProfileTest.jsonfile
    row=fixtures.CLIColorProfileTest.row
    box=fixtures.CLIColorProfileTest.box
    setup_case=fixtures.CLIColorProfileTest.setup_case
    hold_entry=fixtures.CLIColorProfileTest.hold_entry
    flags=fixtures.CLIColorProfileTest.flags

    def test_held_alias_not_opened_and_pins_enforced(self):
        held=self.row(1)
        alias=copy.deepcopy(held)
        alias.update(record_id="private2",file="photo2.png")
        self.put(alias["file"],(self.root/held["file"]).read_bytes())
        active=[self.row(3),self.row(4),self.row(5,"tractus")]
        flags=dict(zip((f:=self.flags([held,alias]+active,active,[alias]))[::2],f[1::2]))
        (self.root/held["file"]).unlink()
        (self.root/alias["file"]).unlink()
        params=[flags["--registry"],flags["--registry-sha256"],flags["--boxes"],
                flags["--boxes-sha256"],flags["--holds"],flags["--holds-sha256"]]
        with a.v._root_fd(self.root) as fd, patch.object(a.v,"_private_read",wraps=a.v._private_read) as read:
            rows,_,supported,excluded,_,_=a.gallery(fd,*params,params[::2])
            self.assertEqual((len(rows),len(supported),excluded),(3,2,2))
            self.assertNotIn("photo1.png",[call.args[1] for call in read.call_args_list])
            self.assertNotIn("photo2.png",[call.args[1] for call in read.call_args_list])
        params[-1]="a"*64
        with a.v._root_fd(self.root) as fd,self.assertRaises(a.h.NasoFieldError):
            a.gallery(fd,*params,params[::2])
