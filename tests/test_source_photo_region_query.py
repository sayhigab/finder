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
from finder_audit import source_photo_rights_hold as rights
import test_source_photo_parts as fixture


class RegionQueryTest(unittest.TestCase):
    setUp=fixture.PartsTest.setUp
    put=fixture.PartsTest.put
    jsonfile=fixture.PartsTest.jsonfile
    row=fixture.PartsTest.row
    box=fixture.PartsTest.box
    setup_case=fixture.PartsTest.setup_case
    review=fixture.PartsTest.review

    def case(self, control=True, query_in_gallery=False, related_credit=True, query_alias=False, extra_non_gallery=False):
        query=self.row(1)
        rows=[self.row(2),self.row(3,"chirurgus"),self.row(4,"coeruleus")]
        if control: rows.append(self.row(5,"tractus"))
        if related_credit: rows[0]["photo_credit"]=" PRIVATE  CREDIT 1 " .strip()
        gal=rows+[query] if query_in_gallery else rows
        other=[]
        if query_alias:
            alias=self.row(6)
            query["duplicate_group"]=alias["duplicate_group"]="f"*64
            alias["photo_credit"]=query["photo_credit"]
            other.append(alias)
        if extra_non_gallery:
            other.append(self.row(7,"chirurgus"))
        flags,cfg=fixture.PartsTest.setup_regions(self, rows+[query]+other, [self.review(r) for r in gal], [self.box(r) for r in gal])
        obj={"schema":x.SCHEMA,"usage":x.r.USAGE,"exposure":"previously_viewed","role":"challenge",
             "registry_sha256":flags[flags.index("--registry-sha256")+1],"boxes_sha256":flags[flags.index("--boxes-sha256")+1],
             "regions_sha256":flags[flags.index("--regions-sha256")+1],"record_id":query["record_id"],
             "original_sha256":query["sha256"],"crop_rule":x.s.RULE,"region_rule":x.p.RULE,"regions_frozen_before_scores":True,
             "focal_readings":self.box(query)["readings"],"regions":self.review(query)["regions"]}
        flags += ["--query-review","query-review.json","--query-review-sha256",self.jsonfile("query-review.json",obj)]
        hold={"schema":rights.SCHEMA,"usage":x.r.USAGE,"registry_sha256":obj["registry_sha256"],"holds":[]}
        flags += ["--holds","holds.json","--holds-sha256",self.jsonfile("holds.json",hold)]
        return flags,cfg,obj

    def put_hold(self,flags,token):
        reg=json.loads((self.root/"registry.json").read_bytes())
        row=next(r for r in reg["rows"] if r["record_id"]==token)
        hold=json.loads((self.root/"holds.json").read_bytes())
        hold["holds"]=[{"record_id":token,"original_sha256":row["sha256"],
            "reason":"conflicting_license","evidence_urls":["https://museum.invalid/private-rights"],"note":"Private rights hold"}]
        flags[flags.index("--holds-sha256")+1]=self.jsonfile("holds.json",hold)
        return row["sha256"]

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
        self.assertEqual(out["rights_hold_manifest_sha256"],flags[flags.index("--holds-sha256")+1])
        self.assertEqual(set(out["comparisons"]),set(x.p.METHODS))
        for ranking in out["comparisons"].values():
            self.assertEqual({r["taxon_name"] for r in ranking},set(out["available_nominal_taxa"]))
            self.assertNotIn("Acanthurus bahianus",[r["taxon_name"] for r in ranking])

    def test_missing_control_no_model(self):
        flags,cfg,_=self.case(control=False)
        results,*calls=self.call(flags,cfg)
        self.assertEqual(calls,[0,0]);self.assertEqual(results[0]["comparisons"],{})
        self.assertEqual(results[0]["reason"],"insufficient_target_or_control_support")

    def test_held_challenge_or_digital_alias_rejected_before_any_image_inspection(self):
        for alias in (False,True):
            flags,cfg,_=self.case(query_alias=alias)
            self.put_hold(flags,"private6" if alias else "private1")
            with patch.object(x.r,"image_info",side_effect=AssertionError("No decode")) as inspect,\
                    patch.object(x.p,"read_focal",side_effect=AssertionError("No crop")) as focal:
                for policy in ("both","caudal_only"):
                    self.assertEqual(self.call(flags+["--region-policy",policy],cfg,2)[1:],(0,0))
                inspect.assert_not_called();focal.assert_not_called()

    def test_stale_gallery_boxes_on_hold_rejected_without_decoding_held_asset(self):
        flags,cfg,_=self.case()
        blocked=self.put_hold(flags,"private2")
        inspect=x.r.image_info
        def spy(raw):
            self.assertNotEqual(x.h._digest(raw),blocked)
            return inspect(raw)
        with patch.object(x.r,"image_info",side_effect=spy),\
                patch.object(x.p,"read_focal",side_effect=AssertionError("No crop")) as focal:
            self.assertEqual(self.call(flags,cfg,2)[1:],(0,0))
            focal.assert_not_called()

    def test_unrelated_held_non_gallery_still_allows_eligible_query(self):
        flags,cfg,_=self.case(extra_non_gallery=True)
        blocked=self.put_hold(flags,"private7")
        inspect=x.r.image_info
        seen=[]
        def spy(raw):
            digest=x.h._digest(raw)
            self.assertNotEqual(digest,blocked)
            seen.append(digest)
            return inspect(raw)
        with patch.object(x.r,"image_info",side_effect=spy):
            result,loads,encodes=self.call(flags,cfg)
        self.assertEqual((loads,encodes),(1,12))
        self.assertEqual(len(seen),5)
        self.assertEqual(result[0]["status"],"abstain")
        self.assertEqual(result[0]["rights_hold_manifest_sha256"],flags[flags.index("--holds-sha256")+1])

    def test_missing_or_bad_hold_pin_blocks_before_decode(self):
        flags,cfg,_=self.case()
        with patch.object(x.r,"image_info",side_effect=AssertionError("No decode")) as inspect:
            bad=flags.copy();bad[bad.index("--holds-sha256")+1]="a"*64
            self.assertEqual(self.call(bad,cfg,2)[1:],(0,0))
            args=flags[:-4]
            with contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:x.main(args)
            self.assertEqual(exc.exception.code,2);inspect.assert_not_called()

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

    def repin_review(self, flags, obj):
        flags[flags.index("--query-review-sha256")+1]=self.jsonfile("query-review.json",obj)

    def test_caudal_explicit_opt_in_and_same_joint_gallery(self):
        flags,cfg,obj=self.case()
        both,*_=self.call(flags,cfg)
        explicit,*_=self.call(flags+["--region-policy","both"],cfg)
        self.assertEqual(both,explicit)
        self.assertNotIn("region_policy",both[0])
        obj["regions"]["dorsal_margin"]=None
        self.repin_review(flags,obj)
        result,*calls=self.call(flags,cfg)
        self.assertEqual(calls,[0,0]);self.assertEqual(result[0]["comparisons"],{})
        caudal,*calls=self.call(flags+["--region-policy","caudal_only"],cfg)
        self.assertEqual(calls,[1,8]) # query plus same three gallery rows, two views each
        out=caudal[0]
        self.assertEqual(out["region_policy"],"caudal_only")
        self.assertEqual(out["rule"],x.CAUDAL_RULE)
        self.assertEqual(set(out["comparisons"]),set(x.CAUDAL_METHODS))
        self.assertEqual(out["available_nominal_taxa"],both[0]["available_nominal_taxa"])
        self.assertEqual(out["excluded_related_gallery_assets"],both[0]["excluded_related_gallery_assets"])
        self.assertEqual(out["control_reference_assets"],1)
        self.assertEqual(out["status"],"abstain")
        self.assertIsNone(out["identified_taxon"])
        # Removing the dorsal key is also explicitly admissible only here.
        obj["regions"].pop("dorsal_margin");self.repin_review(flags,obj)
        self.assertEqual(self.call(flags,cfg,2)[1:],(0,0))
        self.assertEqual(self.call(flags+["--region-policy","caudal_only"],cfg)[1:],(1,8))
        # A gallery record without agreed dorsal is NOT added by this mode.
        gallery=json.loads((self.root/"regions.json").read_bytes())
        gallery["rows"][-1]["regions"]["dorsal_margin"]=None
        pin=self.jsonfile("regions.json",gallery)
        flags[flags.index("--regions-sha256")+1]=pin
        obj["regions_sha256"]=pin;self.repin_review(flags,obj)
        result,*calls=self.call(flags+["--region-policy","caudal_only"],cfg)
        self.assertEqual(calls,[0,0]);self.assertEqual(result[0]["control_reference_assets"],0)
        self.assertEqual(result[0]["comparisons"],{})

    def test_tail_missing_or_unusable_no_model_and_fixed_hybrid(self):
        for variant in ("missing","marker","pixel"):
            flags,cfg,obj=self.case()
            if variant=="missing":obj["regions"].pop("caudal_posterior")
            elif variant=="marker":obj["regions"]["caudal_posterior"][0]["visible_label_or_marker"]=True
            else:
                for reading in obj["regions"]["caudal_posterior"]:reading["box"]=[0,0,100,200]
            self.repin_review(flags,obj)
            result,*calls=self.call(flags+["--region-policy","caudal_only"],cfg)
            self.assertEqual(calls,[0,0]);self.assertEqual(result[0]["comparisons"],{})
        a={"focal":np.array([1.,0.]),"caudal_posterior":np.array([1.,0.])}
        b={"focal":np.array([1.,0.]),"caudal_posterior":np.array([0.,1.])}
        self.assertEqual(x.affinity(a,b,"dinov2_focal"),1.)
        self.assertEqual(x.affinity(a,b,"dinov2_caudal_only"),0.)
        self.assertEqual(x.affinity(a,b,"dinov2_body_caudal_hybrid"),.5)

if __name__ == "__main__":unittest.main()
