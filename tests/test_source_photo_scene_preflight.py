"""Synthetic tests of geometry and abstention; not biological ground truth."""
import io
import json
import unittest
from PIL import Image
from finder_audit import source_photo_scene_preflight as x
import test_source_photo_preview_gate as fixture


class SceneTest(unittest.TestCase):
    setUp=fixture.PreviewTest.setUp
    put=fixture.PreviewTest.put

    def reviews(self, a, b):
        return [{"reviewer":name,"scene_focal":"context_only","candidates":[
            {"box":box,"pose":"lateral","isolation":"uncertain","complete":True} for box in boxes]}
            for name,boxes in (("reader A",a),("reader B",b))]

    def run_scene(self, reviews):
        buf=io.BytesIO();Image.new("RGB",(1000,1000)).save(buf,format="PNG")
        data=buf.getvalue(); sha=self.put("scene.png",data)
        manifest={"schema":x.SCHEMA,"usage":x.r.USAGE,"source_file":"scene.png","source_sha256":sha,
                  "source_bytes":len(data),"reviews":reviews}
        pin=self.put("review.json",json.dumps(manifest).encode())
        return x.run(self.root,"review.json",pin,x.r.USAGE)

    def test_crop_area_reset_stays_abstaining(self):
        a=[100,100,300,220];b=[105,100,300,225]
        result=self.run_scene(self.reviews([a],[b]))
        self.assertEqual(result['mutually_unique_links'],1)
        self.assertEqual(result['native_pixel_floor_pass'],1)
        self.assertEqual(result['source_area_below_5pct'],1)
        self.assertEqual(result['crop_only_geometry_disagreement'],1)
        self.assertEqual(result['admitted_candidates'],0)
        self.assertFalse(result['model_eligible'])
        self.assertIsNone(result['identified_taxon'])

    def test_ambiguous_matching_never_picks_first(self):
        a=[100,100,300,250];b=[101,100,301,250];c=[110,100,310,250]
        result=self.run_scene(self.reviews([a],[b,c]))
        self.assertEqual(result['iou70_links'],2)
        self.assertEqual(result['ambiguous_links'],2)
        self.assertEqual(result['mutually_unique_links'],0)
        self.assertEqual(result['counterfactual_crop_only_pass'],0)

    def test_native_floor_and_relative_area_distinct(self):
        small=[10,10,100,80];large=[400,400,800,600]
        result=self.run_scene(self.reviews([small,large],[large,small]))
        self.assertEqual(result['mutually_unique_links'],2)
        self.assertEqual(result['native_pixel_floor_pass'],1)
        self.assertEqual(result['counterfactual_original_box_pass'],1)
        self.assertEqual(result['counterfactual_crop_only_pass'],1)
        self.assertEqual(result['crop_only_geometry_disagreement'],0)

    def test_duplicate_reviewer_or_box_and_bounds_rejected(self):
        box=[0,0,200,200]
        reviews=self.reviews([box],[box]); reviews[1]['reviewer']='READER A'
        with self.assertRaises(x.h.NasoFieldError):self.run_scene(reviews)
        with self.assertRaises(x.h.NasoFieldError):self.run_scene(self.reviews([box,box],[box]))
        with self.assertRaises(x.h.NasoFieldError):self.run_scene(self.reviews([[0,0,1001,200]],[box]))
        with self.assertRaises(x.h.NasoFieldError):self.run_scene(self.reviews([[False,0,200,200]],[box]))
