"""Synthetic external challenge query, not real model/biological validation."""
import contextlib
import io
import json
import socket
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from finder_audit import source_photo_region_query as x
import test_source_photo_parts as fixture


class RegionQueryTest(unittest.TestCase):
    setUp=fixture.PartsTest.setUp
    put=fixture.PartsTest.put
    jsonfile=fixture.PartsTest.jsonfile
    row=fixture.PartsTest.row
    box=fixture.PartsTest.box
    setup_case=fixture.PartsTest.setup_case
    review=fixture.PartsTest.review

    def case(self, control=True, query_in_gallery=False, related_credit=True):
        query=self.row(1)
        rows=[self.row(2),self.row(3,"chirurgus"),self.row(4,"coeruleus")]
        if control: rows.append(self.row(5,"tractus"))
        if related_credit: rows[0]["photo_credit"]=" PRIVATE  CREDIT 1 " .strip()
        gal=rows+[query] if query_in_gallery else rows
        flags,cfg=fixture.PartsTest.setup_regions(self, rows+[query], [self.review(r) for r in gal], [self.box(r) for r in gal])
        obj={"schema":x.SCHEMA,"usage":x.r.USAGE,"exposure":"previously_viewed","role":"challenge",
             "registry_sha256":flags[flags.index("--registry-sha256")+1],"boxes_sha256":flags[flags.index("--boxes-sha256")+1],
             "regions_sha256":flags[flags.index("--regions-sha256")+1],"record_id":query["record_id"],
             "original_sha256":query["sha256"],"crop_rule":x.s.RULE,"region_rule":x.p.RULE,"regions_frozen_before_scores":True,
             "focal_readings":self.box(query)["readings"],"regions":self.review(query)["regions"]}
        flags += ["--query-review","query-review.json","--query-review-sha256",self.jsonfile("query-review.json",obj)]
        return flags,cfg,obj

    def call(self, flags,cfg,expect=0,repeats=1):
        out,err=io.StringIO(),io.StringIO()
        def vector(model,im):
            for connect in (lambda: socket.create_connection(("127.0.0.1",1)),
                            lambda: socket.socket().connect_ex(("127.0.0.1",1))):
                with self.assertRaises(RuntimeError): connect()
            v=np.zeros(x.h.FEATURES,dtype=np.float32);v[0]=1;return v
        torch=SimpleNamespace(get_num_threads=lambda:1,get_num_interop_threads=lambda:1,set_num_threads=lambda n:None,
                              set_num_interop_threads=lambda n:None)
        results=[]
        with patch.object(x,"CONFIG_SHA256",cfg),patch.object(x.h,"_validate_backbone_config_bytes"),\
                patch.object(x.h,"_validate_backbone_weight_bytes"),patch.object(x.h,"load_backbone_bytes",return_value=object()) as load,\
                patch.object(x.d,"_dino_descriptor",side_effect=vector) as encode,patch.dict(sys.modules,{"torch":torch}):
            for _ in range(repeats):
                out,err=io.StringIO(),io.StringIO()
                with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err): status=x.main(flags)
                self.assertEqual(status,expect,err.getvalue())
                for secret in ("private1","private2","reader-a","photo1.png","museum.invalid","Private Credit"):
                    self.assertNotIn(secret,out.getvalue()+err.getvalue())
                if expect: self.assertEqual(out.getvalue(),"")
                else: results.append(json.loads(out.getvalue()))
        return results,load.call_count,encode.call_count

    def test_same_credit_excluded_no_query_label_and_repeated_runtime(self):
        flags,cfg,_=self.case()
        results,loads,encodes=self.call(flags,cfg,repeats=2)
        self.assertEqual((loads,encodes),(2,24))  # query + 3 eligible refs, 3 views each
        self.assertEqual(results[0],results[1]);out=results[0]
        self.assertEqual(out["excluded_related_gallery_assets"],1)
        self.assertEqual(out["supported_target_taxa"],2)
        self.assertEqual(out["control_reference_assets"],1)
        self.assertEqual(out["status"],"abstain")
        self.assertIsNone(out["identified_taxon"]);self.assertIsNone(out["confidence"])
        self.assertFalse(out["scientific_validation"])
        self.assertEqual(set(out["comparisons"]),set(x.p.METHODS))
        for ranking in out["comparisons"].values():
            self.assertEqual({r["taxon_name"] for r in ranking},set(out["available_nominal_taxa"]))
            self.assertNotIn("Acanthurus bahianus",[r["taxon_name"] for r in ranking])

    def test_missing_control_no_model(self):
        flags,cfg,_=self.case(control=False)
        results,*calls=self.call(flags,cfg)
        self.assertEqual(calls,[0,0]);self.assertEqual(results[0]["comparisons"],{})
        self.assertEqual(results[0]["reason"],"insufficient_target_or_control_support")

    def test_query_in_gallery_unknown_identity_or_pin_fail(self):
        flags,cfg,_=self.case(query_in_gallery=True);self.assertEqual(self.call(flags,cfg,2)[1:],(0,0))
        for field,val in (("record_id","unknown"),("original_sha256","a"*64),("regions_sha256","a"*64),("role","gallery")):
            flags,cfg,obj=self.case();obj[field]=val
            flags[flags.index("--query-review-sha256")+1]=self.jsonfile("query-review.json",obj)
            self.assertEqual(self.call(flags,cfg,2)[1:],(0,0))
        flags,cfg,_=self.case();flags[flags.index("--query-review-sha256")+1]="a"*64
        self.assertEqual(self.call(flags,cfg,2)[1:],(0,0))

    def test_invalid_regions_and_geometry_no_model(self):
        for change in ("visibility","pixel","marker","focal"):
            flags,cfg,obj=self.case()
            if change=="visibility":obj["regions"]["caudal_posterior"][0]["visibility"]="indeterminate"
            elif change=="pixel":
                for reading in obj["regions"]["caudal_posterior"]:reading["box"]=[0,0,100,200]
            elif change=="marker":obj["regions"]["dorsal_margin"][0]["visible_label_or_marker"]=True
            else:obj["focal_readings"][0]["box"]=[False,0,1000,1000]
            flags[flags.index("--query-review-sha256")+1]=self.jsonfile("query-review.json",obj)
            results,*calls=self.call(flags,cfg,2 if change=="focal" else 0)
            self.assertEqual(calls,[0,0])
            if results:self.assertEqual(results[0]["comparisons"],{})

if __name__ == "__main__":unittest.main()
