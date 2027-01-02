"""Synthetic-only tests for the common-subset anatomical-region comparison."""
import contextlib
import copy
import io
import json
import socket
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from finder_audit import source_photo_parts as p
import test_source_photo_retrieval as fixture


class PartsTest(unittest.TestCase):
    setUp = fixture.RetrievalTest.setUp
    put = fixture.RetrievalTest.put
    jsonfile = fixture.RetrievalTest.jsonfile
    row = fixture.RetrievalTest.row
    box = fixture.RetrievalTest.box
    setup_case = fixture.RetrievalTest.setup_case

    def base(self):
        return [self.row(1),self.row(2),self.row(3,"chirurgus"),self.row(4,"chirurgus")]

    def review(self, row):
        def readings(box):
            return [{"reviewer":name,"visibility":"observable","visible_label_or_marker":False,
                     "box":list(box)} for name in ("reader-a","reader-b")]
        return {"record_id":row["record_id"],"original_sha256":row["sha256"],
                "regions":{"caudal_posterior":readings([700,200,990,800]),
                           "dorsal_margin":readings([100,0,800,300])}}

    def setup_regions(self, rows, reviews=None, boxes=None):
        flags,_,_=self.setup_case(rows,boxes)
        obj={"schema":p.SCHEMA,"usage":p.r.USAGE,"exposure":"previously_viewed",
             "registry_sha256":flags[flags.index("--registry-sha256")+1],
             "boxes_sha256":flags[flags.index("--boxes-sha256")+1],
             "region_rule":p.RULE,"regions_frozen_before_scores":True,
             "rows":[self.review(x) for x in rows] if reviews is None else reviews}
        pin=self.jsonfile("regions.json",obj)
        cfg=self.put("config.json",b"synthetic config")
        self.put("weights.safetensors",b"synthetic weights")
        flags += ["--regions","regions.json","--regions-sha256",pin,"--backbone","weights.safetensors",
                  "--backbone-config","config.json","--usage",p.r.USAGE]
        return flags,cfg

    def call(self, flags, cfg, good=True):
        if "--holds" not in flags:
            flags = fixture.with_holds(self, flags)
        out,err=io.StringIO(),io.StringIO()
        def vector(model,im):
            self.assertIsNotNone(model)
            with self.assertRaises(RuntimeError):
                socket.create_connection(("127.0.0.1",1))
            return np.ones(3)/np.sqrt(3)
        torch=SimpleNamespace(get_num_threads=lambda: 1,get_num_interop_threads=lambda: 1,set_num_threads=lambda n: None,set_num_interop_threads=lambda n:None)
        with patch.object(p,"CONFIG_SHA256",cfg),patch.object(p.h,"_validate_backbone_config_bytes"),\
                patch.object(p.h,"_validate_backbone_weight_bytes"),\
                patch.object(p.h,"load_backbone_bytes",return_value=object()) as load,\
                patch.object(p.d,"_dino_descriptor",side_effect=vector) as encode,\
                patch.dict(sys.modules,{"torch":torch}),contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=p.main(flags)
        self.assertEqual(status,0 if good else 2,err.getvalue())
        for secret in ("private1","Private Credit","museum.invalid","photo1.png","reader-a"):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        return (json.loads(out.getvalue()) if good else err.getvalue(),load.call_count,encode.call_count)

    def test_common_subset_comparison_and_control(self):
        rows=self.base()+[self.row(5,"tractus")]
        flags,cfg=self.setup_regions(rows)
        out,load,encode=self.call(flags,cfg)
        self.assertEqual(out["common_target_assets"],4)
        self.assertEqual(out["rights_hold_manifest_sha256"], p.h._digest((self.root/"holds.json").read_bytes()))
        self.assertEqual(out["common_control_assets"],1)
        self.assertEqual(out["supported_queries"],4)
        self.assertEqual(out["supported_target_taxa"],2)
        self.assertEqual(encode,15)
        self.assertEqual(load,1)
        self.assertEqual(set(out["comparisons"]),set(p.METHODS))
        for method in p.METHODS:
            self.assertEqual(out["comparisons"][method]["supported_queries"],4)
            self.assertLessEqual(out["comparisons"][method]["nominal_neighbor_hits"],4)
        for key in ("model_eligible","training_performed","scientific_validation","independence_certified"):
            self.assertFalse(out[key])
        self.assertIsNone(out["confidence"])

    def test_one_missing_region_excludes_from_all_methods(self):
        rows=self.base()+[self.row(5,"coeruleus"),self.row(6,"coeruleus")]
        reviews=[self.review(x) for x in rows]
        reviews[5]["regions"]["dorsal_margin"]=None
        flags,cfg=self.setup_regions(rows,reviews)
        out,_,encode=self.call(flags,cfg)
        self.assertEqual(out["common_target_assets"],5)
        self.assertEqual(out["unusable_region_reviews"],1)
        self.assertEqual(out["supported_queries"],4)
        self.assertEqual(encode,15)
        self.assertTrue(all(x["supported_queries"]==4 for x in out["comparisons"].values()))

    def test_bad_or_discordant_region_excludes_without_imputation(self):
        rows=self.base()
        for change in ("iou","marker","uncertain","visibility","same_reader","small","missing"):
            reviews=[self.review(x) for x in rows]
            region=reviews[0]["regions"]["caudal_posterior"]
            if change=="iou": region[1]["box"]=[0,0,300,300]
            elif change=="marker": region[1]["visible_label_or_marker"]=True
            elif change=="uncertain": region[1]["visible_label_or_marker"]="uncertain"
            elif change=="visibility": region[1]["visibility"]="indeterminate"
            elif change=="same_reader": region[1]["reviewer"]="READER-A"
            elif change=="small":
                for item in region: item["box"]=[0,0,100,100]
            elif change=="missing": reviews[0]["regions"].pop("caudal_posterior")
            flags,cfg=self.setup_regions(rows,reviews)
            out,load,encode=self.call(flags,cfg)
            self.assertEqual(out["unusable_region_reviews"],1)
            self.assertEqual(out["status"],"abstain")
            self.assertEqual(out["comparisons"],{})
            self.assertEqual((load,encode),(0,0))

    def test_area_and_pixel_floor(self):
        rows=self.base()
        reviews=[self.review(x) for x in rows]
        # 100*200 = exactly 2% but 32px wide of the 320px focal crop.
        for reader in reviews[0]["regions"]["caudal_posterior"]: reader["box"]=[0,0,100,200]
        self.assertEqual(p.region_box(reviews[0]["regions"]["caudal_posterior"]),(0,0,100,200))
        flags,cfg=self.setup_regions(rows,reviews)
        out,_,encode=self.call(flags,cfg)
        self.assertEqual(out["below_region_pixel_floor"],1)
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(encode,0)
        self.assertEqual(p.crop_region(Image.new("RGB",(500,300)),(0,0,100,100)).size,(50,30))

    def test_pin_and_unapproved_focal_fail_closed(self):
        rows=self.base()
        flags,cfg=self.setup_regions(rows)
        bad=flags.copy();bad[bad.index("--regions-sha256")+1]="a"*64
        self.assertEqual(self.call(bad,cfg,False)[1:],(0,0))
        for change in ("sha","bool","duplicate","unknown"):
            reviews=[self.review(x) for x in rows]
            if change=="sha":reviews[0]["original_sha256"]="a"*64
            elif change=="bool":reviews[0]["regions"]["dorsal_margin"][0]["box"][0]=False
            elif change=="duplicate":reviews.append(copy.deepcopy(reviews[0]))
            elif change=="unknown":reviews[0]["record_id"]="unknown"
            flags,cfg=self.setup_regions(rows,reviews)
            self.assertEqual(self.call(flags,cfg,False)[1:],(0,0))
        flags,cfg=self.setup_regions(rows,boxes=[self.box(x) for x in rows[1:]])
        self.assertEqual(self.call(flags,cfg,False)[1:],(0,0))

    def test_equal_source_credit_or_missing_event_no_support(self):
        rows=self.base()
        rows[0]["source_event"]=rows[1]["source_event"]
        rows[2]["photo_credit"]="PRIVATE CREDIT 4"
        flags,cfg=self.setup_regions(rows)
        out,load,encode=self.call(flags,cfg)
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["comparisons"],{})
        self.assertEqual((load,encode),(0,0))
        rows[0]["source_event"]=None
        self.assertEqual(p.query_support(rows, rows)[0],[])

    def test_hidden_bridge_outside_region_subset(self):
        rows=self.base()+[self.row(5,"tractus")]
        rows[4]["photo_credit"]=rows[0]["photo_credit"]
        rows[4]["source_event"]=rows[1]["source_event"]
        flags,cfg=self.setup_regions(rows,reviews=[self.review(x) for x in rows[:4]])
        out,load,encode=self.call(flags,cfg)
        self.assertEqual(out["comparison_rule"],p.s.COMPARISON_RULE)
        self.assertEqual(out["supported_queries"],2)
        self.assertEqual(out["supported_target_taxa"],1)
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(out["comparisons"],{})
        self.assertEqual((load,encode),(0,0))

    def test_fixed_weights_same_neighbor(self):
        a={"focal":np.array([1.,0.]),"caudal_posterior":np.array([1.,0.]),"dorsal_margin":np.array([1.,0.])}
        b={"focal":np.array([1.,0.]),"caudal_posterior":np.array([0.,1.]),"dorsal_margin":np.array([.6,.8])}
        self.assertAlmostEqual(p.similarity(a,b,"dinov2_focal"),1.)
        self.assertAlmostEqual(p.similarity(a,b,"dinov2_region_equal"),.3)
        self.assertAlmostEqual(p.similarity(a,b,"dinov2_body_region_hybrid"),.65)


if __name__=="__main__":
    unittest.main()
