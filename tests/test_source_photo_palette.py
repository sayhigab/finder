"""Synthetic-only palette tests: fixed bins, brightness scaling and shared support."""
import json
import subprocess
import sys
import unittest

import numpy as np
from PIL import Image

from finder_audit import source_photo_palette as a
import test_source_photo_parts as fixture
import test_source_photo_retrieval as retrieval_fixture


class HistogramTest(unittest.TestCase):
    def test_normalized_all_pixels_and_zero_sum_bin(self):
        rgb=np.array([[[255,0,0],[0,255,0],[0,0,255],[0,0,0],[128,128,128]]],dtype=np.uint8)
        image=Image.fromarray(np.tile(rgb,(a.TILE_ROWS+1,1,1)))
        hist=a.histograms(image)
        self.assertEqual(hist["hsv"].shape,(192,))
        self.assertEqual(hist["rgb_chromaticity"].shape,(145,))
        for h in hist.values():
            self.assertAlmostEqual(float(h.sum()),1.0)
            self.assertTrue(np.all(h>=0))
        chroma=hist["rgb_chromaticity"]
        self.assertAlmostEqual(chroma[a.CHROMA_ZERO],.2)
        self.assertAlmostEqual(chroma[11*12],.2) # red endpoint
        self.assertAlmostEqual(chroma[11],.2) # green endpoint
        self.assertAlmostEqual(chroma[0],.2) # blue endpoint
        self.assertAlmostEqual(chroma[4*12+4],.2) # achromatic nonzero

    def test_uniform_multiplicative_rgb_chroma_invariance_within_limits(self):
        rgb=np.array([[[10,20,30],[20,40,60],[0,0,0],[30,30,30]]],dtype=np.uint8)
        bright=(rgb.astype(np.uint16)*4).astype(np.uint8) # max 240, no clipping
        a0=a.histograms(Image.fromarray(rgb))
        a1=a.histograms(Image.fromarray(bright))
        np.testing.assert_array_equal(a0["rgb_chromaticity"],a1["rgb_chromaticity"])
        self.assertAlmostEqual(a.affinity(a0["rgb_chromaticity"],a1["rgb_chromaticity"]),1.)
        self.assertLess(a.affinity(a0["hsv"],a1["hsv"]),1.)
        self.assertGreaterEqual(a.affinity(a0["hsv"],a1["hsv"]),0.)

    def test_black_defined_separately_and_invalid_mode(self):
        black=a.histograms(Image.new("RGB",(2,3)))
        self.assertEqual(black["rgb_chromaticity"][a.CHROMA_ZERO],1.)
        self.assertEqual(black["hsv"][0],1.)
        self.assertRaises(a.h.NasoFieldError,a.histograms,Image.new("RGBA",(2,3)))

    def test_equal_region_affinity_not_pixel_pooling(self):
        x=np.array([1.,0.]);y=np.array([0.,1.])
        f1={k:{"hsv":x,"rgb_chromaticity":x} for k in ("focal",*a.p.REGIONS)}
        f2={"focal":{"hsv":y,"rgb_chromaticity":x},
            "caudal_posterior":{"hsv":x,"rgb_chromaticity":y},
            "dorsal_margin":{"hsv":y,"rgb_chromaticity":x}}
        self.assertEqual(a.similarity(f1,f2,"hsv_focal"),0.)
        self.assertEqual(a.similarity(f1,f2,"rgb_chromaticity_focal"),1.)
        self.assertEqual(a.similarity(f1,f2,"hsv_regions_equal"),.5)
        self.assertEqual(a.similarity(f1,f2,"rgb_chromaticity_regions_equal"),.5)


class PaletteCLITest(unittest.TestCase):
    setUp=fixture.PartsTest.setUp
    put=fixture.PartsTest.put
    jsonfile=fixture.PartsTest.jsonfile
    row=fixture.PartsTest.row
    box=fixture.PartsTest.box
    setup_case=fixture.PartsTest.setup_case
    base=fixture.PartsTest.base
    review=fixture.PartsTest.review

    def flags(self,rows,reviews=None,boxes=None):
        # Reuse exactly the established synthetic focal/region fixture.
        flags,_=fixture.PartsTest.setup_regions(self,rows,reviews,boxes)
        return retrieval_fixture.with_holds(self, flags[:flags.index("--backbone")]+["--usage",a.r.USAGE])

    def cli(self,flags,good=True):
        p=subprocess.run([sys.executable,"-m","finder_audit.source_photo_palette",*flags],
                         capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if good else 2,p.stderr)
        for secret in ("private1","Private Credit","museum.invalid","photo1.png","reader-a"):
            self.assertNotIn(secret,p.stdout+p.stderr)
        if not good:
            self.assertEqual(p.stdout,"")
            return
        return json.loads(p.stdout)

    def test_common_subset_four_methods(self):
        rows=self.base()+[self.row(5,"tractus")]
        out=self.cli(self.flags(rows))
        self.assertEqual(out["common_target_assets"],4)
        self.assertEqual(out["rights_hold_manifest_sha256"], a.h._digest((self.root/"holds.json").read_bytes()))
        self.assertEqual(out["common_control_assets"],1)
        self.assertEqual(out["supported_queries"],4)
        self.assertEqual(out["supported_target_taxa"],2)
        self.assertEqual(set(out["comparisons"]),set(a.METHODS))
        self.assertTrue(all(x["supported_queries"]==4 for x in out["comparisons"].values()))
        for flag in ("model_eligible","training_performed","scientific_validation","independence_certified",
                     "biological_colour_confirmation"):
            self.assertFalse(out[flag])
        self.assertIsNone(out["confidence"])

    def test_incomplete_region_excluded_same_set_and_abstain(self):
        rows=self.base()
        reviews=[self.review(x) for x in rows]
        reviews[0]["regions"]["caudal_posterior"][1]["visibility"]="indeterminate"
        out=self.cli(self.flags(rows,reviews))
        self.assertEqual(out["unusable_region_reviews"],1)
        self.assertEqual(out["common_target_assets"],3)
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(out["comparisons"],{})
        reviews=[self.review(x) for x in rows]
        for item in reviews[0]["regions"]["dorsal_margin"]:item["box"]=[0,0,100,200]
        out=self.cli(self.flags(rows,reviews))
        self.assertEqual(out["below_region_pixel_floor"],1)
        self.assertEqual(out["comparisons"],{})

    def test_event_credit_exclusions_and_unknown_provenance(self):
        rows=self.base()
        rows[0]["source_event"]=rows[1]["source_event"]
        rows[2]["photo_credit"]="PRIVATE CREDIT 4"
        out=self.cli(self.flags(rows))
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["queries_without_nominal_match"],4)
        self.assertEqual(out["comparisons"],{})
        rows[0]["source_event"]=None
        self.assertEqual(self.cli(self.flags(rows))["status"],"abstain")

    def test_pin_and_original_tamper_fail_closed(self):
        rows=self.base()
        flags=self.flags(rows)
        for param in ("--registry-sha256","--boxes-sha256","--regions-sha256"):
            bad=flags.copy();bad[bad.index(param)+1]="a"*64
            self.cli(bad,False)
        self.put(rows[0]["file"],b"tampered")
        self.cli(flags,False)


if __name__=="__main__":
    unittest.main()
