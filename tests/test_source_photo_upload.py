"""Upload flow: real input geometry and documentary parser; synthetic model receipt."""
import contextlib
import io
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

from finder_audit import source_photo_upload as u
import test_source_photo_candidate_context as fixture
import test_source_photo_retrieval as retrieval


def image(size=(400,250)):
    data = io.BytesIO()
    Image.new("RGB", size, (55,80,100)).save(data, format="PNG")
    return data.getvalue()


class UploadTest(unittest.TestCase):
    setUp = fixture.ContextTest.setUp
    corpus = fixture.ContextTest.corpus

    def options(self):
        self.corpus([fixture.fact("Acanthurus bahianus")])
        class RowFixture:
            root=self.private
            put=retrieval.RetrievalTest.put
        row=retrieval.RetrievalTest.row(RowFixture(),1)
        def put(name,obj):
            data=json.dumps(obj).encode(); p=self.private/name
            p.write_bytes(data);p.chmod(0o600)
            return u.h._digest(data)
        rp=put("registry.json",{"schema":u.r.REGISTRY,"usage":u.r.USAGE,"rows":[row],"audit":{}})
        hp=put("hold.json",{"schema":u.binding.rights.SCHEMA,"usage":u.r.USAGE,"registry_sha256":rp,"holds":[]})
        return dict(root=self.private, registry="registry.json", registry_pin=rp,
                    boxes="boxes.json", boxes_pin="b"*64,
                    holds_file="hold.json", holds_pin=hp,
                    dino_weights="model.safetensors", dino_config="config.json",
                    bio_weights="bio.bin", bio_config="bio.json",
                    knowledge=self.knowledge, ledger=self.ledger,
                    ledger_pin=self.ledger_pin, corpus_pin=self.corpus_pin, usage=u.r.USAGE)

    def test_missing_or_unsuitable_focal_blocks_before_models(self):
        cases = [
            ("unknown","unknown","unknown",None,"focal_unclear_or_unknown"),
            ("context_only","lateral","absent",(0,0,1000,1000),"focal_unclear_or_unknown"),
            ("unambiguous","other","absent",(0,0,1000,1000),"pose_inadequate_or_unknown"),
            ("unambiguous","lateral","present",(0,0,1000,1000),"marker_present_or_unknown"),
            ("unambiguous","lateral","absent",None,"manual_focal_box_required"),
            ("unambiguous","lateral","absent",(0,0,100,100),"manual_focal_box_invalid_or_small"),
            ("unambiguous","lateral","absent",(0,0,1000,200),"manual_focal_box_invalid_or_small"),
        ]
        opt = self.options()
        with patch.object(u.dual,"run") as query, patch.object(u.context,"from_receipt_bytes") as ctx:
            for focal,pose,marker,box,reason in cases:
                with self.subTest(reason=reason):
                    out=u.run(image(),focal,pose,marker,box,**opt)
                    self.assertEqual(out["reason"],reason)
                    self.assertEqual(out["status"],"abstain")
                    self.assertIsNone(out["query"])
                    self.assertIsNone(out["documentary_context"])
                    self.assertFalse(out["intake"]["fish_presence_verified"])
                    self.assertFalse(out["intake"]["declared_rights_hold_checked"])
                    self.assertIsNone(out["intake"]["rights_hold_manifest_sha256"])
            query.assert_not_called()
            ctx.assert_not_called()

    def test_opt_in_field_environment_blocks_before_pixels_or_metadata(self):
        opt=self.options()
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")), \
                patch.object(u.binding,"source_policy",side_effect=AssertionError("unexpected metadata")), \
                patch.object(u.dual,"run") as query:
            for env in ("surface_uncertain","controlled","other","unknown"):
                out=u.run(b"unopened bytes","unambiguous","lateral","absent",(0,0,1000,1000),field_environment=env,**opt)
                self.assertEqual(out["reason"],"field_environment_not_declared_natural_underwater")
                self.assertFalse(out["intake"]["query_rights_preflight_checked"])
                self.assertFalse(out["intake"]["field_capture"]["field_environment_verified"])
                self.assertEqual(out["intake"]["field_capture"]["guidance_code"],"capture_clear_submerged_view_if_safe")
                self.assertIsNone(out["query"])
            query.assert_not_called()

    def test_bound_source_environment_required_in_field_mode(self):
        opt=self.options();raw=image()
        source=dict(source_raw=raw,source_pin=u.h._digest(raw),source_rect=(0,0,400,250),source_focal="unambiguous")
        with patch.object(u.binding,"verify_pixels",side_effect=AssertionError("unexpected decode")), \
                patch.object(u.binding,"source_policy",side_effect=AssertionError("unexpected metadata")), \
                patch.object(u.dual,"run") as query:
            for env in (None,"surface_uncertain","unknown"):
                out=u.run(raw,"unambiguous","lateral","absent",(0,0,1000,1000),field_environment="natural_underwater",source_environment=env,**source,**opt)
                self.assertEqual(out["reason"],"source_environment_not_declared_natural_underwater")
                self.assertEqual(out["intake"]["source_crop_provenance"],"original_context_not_checked_due_to_environment")
                self.assertIsNone(out["query"])
            with self.assertRaises(u.h.NasoFieldError):
                u.run(raw,"unambiguous","lateral","absent",None,source_environment="natural_underwater",**opt)
            query.assert_not_called()

    def test_natural_field_mode_does_not_release_or_bypass_legacy_guards(self):
        opt=self.options()
        with patch.object(u.dual,"run") as query:
            out=u.run(image(),"context_only","lateral","absent",None,field_environment="natural_underwater",**opt)
            self.assertEqual(out["reason"],"focal_unclear_or_unknown")
            self.assertEqual(out["intake"]["field_capture"]["guidance_code"],"choose_one_visible_fish")
            out=u.run(image(),"unambiguous","lateral","absent",(0,0,100,100),field_environment="natural_underwater",**opt)
            self.assertEqual(out["reason"],"manual_focal_box_invalid_or_small")
            self.assertTrue(out["intake"]["query_rights_preflight_checked"])
            self.assertIsNone(out["identified_taxon"])
            query.assert_not_called()

    def test_accepted_receipt_in_memory_no_query_file_and_no_claims(self):
        opt=self.options()
        before=set(self.private.iterdir())
        receipt=fixture.dual()
        receipt["view_rule"]="whole_and_manual_crop_equal_weight"
        receipt["copy_screen"]={"mode":"hash_geometry","status":"no_candidates",
            "compared_reference_assets":7,"hash_candidates":0,"geometry_candidates":0,
            "geometry_featureless_pairs":0,"candidate_reference_assets":0,
            "confirmed_duplicates":False,"independence_certified":False}
        raw=image()
        with patch.object(u.dual,"run",return_value=receipt) as infer:
            out=u.run(raw,"unambiguous","oblique","absent",(100,100,900,900),**opt)
        args=infer.call_args.args
        self.assertEqual(args[-4:],("hash_geometry",raw,opt["holds_file"],opt["holds_pin"]))
        self.assertIsNone(args[5])
        self.assertEqual(out["intake"]["status"],"declaration_passed")
        self.assertTrue(out["intake"]["declared_rights_hold_checked"])
        self.assertTrue(out["intake"]["query_rights_preflight_checked"])
        self.assertEqual(out["intake"]["rights_hold_manifest_sha256"],opt["holds_pin"])
        self.assertFalse(out["intake"]["rights_authority_certified"])
        self.assertEqual(out["query"],receipt)
        ctx=out["documentary_context"]
        self.assertEqual(ctx["status"],"abstain")
        self.assertEqual(len(ctx["candidates"]),4)
        self.assertEqual(ctx["dual_query_sha256"],u.h._digest(
            (json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()))
        self.assertTrue(all(c["observed_in_query_photo"] is None for row in ctx["candidates"] for c in row["characters"]))
        self.assertIsNone(out["identified_taxon"])
        self.assertFalse(out["scientific_validation"])
        self.assertFalse(out["intake"]["focal_identity_verified"])
        self.assertEqual(set(self.private.iterdir()),before)

    def test_onnx_only_dispatch_and_legacy_separation(self):
        opt=self.options()
        opt.update(dino_weights=None,dino_config=None,bio_weights=None,bio_config=None,onnx_graph="dino.onnx")
        receipt=fixture.onnx()
        receipt["view_rule"]="whole_and_manual_crop_equal_weight"
        raw=image()
        with patch.object(u.q,"run",return_value=receipt) as infer, patch.object(u.dual,"run") as dual:
            out=u.run(raw,"unambiguous","lateral","absent",(100,100,900,900),**opt)
            dual.assert_not_called()
            self.assertEqual(infer.call_args.kwargs,{"onnx_graph":"dino.onnx"})
            self.assertEqual(infer.call_args.args[-4:],("hash_geometry",raw,opt["holds_file"],opt["holds_pin"]))
            self.assertEqual(out["schema"],u.ONNX_SCHEMA)
            self.assertEqual(out["documentary_context"]["schema"],"finder-source-photo-candidate-context-onnx-v1")
            self.assertNotIn("agreement",out["query"])
            self.assertIsNone(out["identified_taxon"])
        with patch.object(u.q,"run") as infer, patch.object(u.dual,"run") as dual:
            self.assertEqual(u.run(raw,"unknown","unknown","unknown",None,**opt)["schema"],u.ONNX_SCHEMA)
            infer.assert_not_called()
            dual.assert_not_called()
        for bad in ({"dino_weights":"model.bin"},{"gallery_cache":"cache.json"},{"gallery_cache_pin":"a"*64}):
            with self.subTest(bad=bad), self.assertRaises(u.h.NasoFieldError):
                u.run(raw,"unknown","unknown","unknown",None,**(opt|bad))

    def test_copy_candidate_remains_abstention_in_documentary_context(self):
        opt=self.options()
        receipt=fixture.dual()
        receipt.update(reason="digital_copy_candidate_review_required",
                       view_rule="whole_and_manual_crop_equal_weight",
                       candidate_reference_assets=0,
                       candidates={"dinov2_frozen":[],"bioclip_frozen":[]},
                       agreement={"status":"not_applicable","shared_nominal_candidates_count":None})
        receipt["copy_screen"]={"mode":"hash_geometry","status":"review_required",
            "compared_reference_assets":7,"hash_candidates":1,"geometry_candidates":1,
            "geometry_featureless_pairs":0,"candidate_reference_assets":1,
            "confirmed_duplicates":False,"independence_certified":False}
        with patch.object(u.dual,"run",return_value=receipt):
            out=u.run(image(),"unambiguous","lateral","absent",(100,100,900,900),**opt)
        self.assertEqual(out["reason"],"digital_copy_candidate_review_required")
        self.assertEqual(out["documentary_context"]["candidates"],[])
        self.assertEqual(out["documentary_context"]["copy_screen_status"],"review_required")
        self.assertIsNone(out["identified_taxon"])

    def test_invalid_input_and_receipt_pin_fail_closed(self):
        opt=self.options()
        with patch.object(u.dual,"run") as infer:
            with self.assertRaises(u.h.NasoFieldError):
                u.run(b"not an image","unambiguous","lateral","absent",(0,0,1000,1000),**opt)
            with self.assertRaises(u.h.NasoFieldError):
                u.run(image(),"unknown","unknown","unknown",None,query_pin="f"*64,**opt)
            infer.assert_not_called()
        # Undeclared/unknown geometry can safely abstain without inspecting
        # bytes or opening registry metadata, even if the bytes are invalid.
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")), \
                patch.object(u.binding,"source_policy",side_effect=AssertionError("unexpected metadata")):
            unknown=u.run(b"not an image","unknown","unknown","unknown",None,**opt)
        self.assertEqual(unknown["reason"],"focal_unclear_or_unknown")
        self.assertFalse(unknown["intake"]["query_rights_preflight_checked"])
        receipt=json.dumps(fixture.dual()).encode()
        with self.assertRaises(ValueError):
            u.context.from_receipt_bytes(receipt,"f"*64,self.knowledge,self.ledger,
                                        self.ledger_pin,self.corpus_pin)

    def test_cli_default_abstention_no_private_paths_or_model_access(self):
        opt=self.options()
        flags=["--private-root",str(self.private),"--registry",opt["registry"],
               "--registry-sha256",opt["registry_pin"],"--boxes",opt["boxes"],
               "--boxes-sha256",opt["boxes_pin"],"--holds",opt["holds_file"],"--holds-sha256",opt["holds_pin"],
               "--dino-weights",opt["dino_weights"],
               "--dino-config",opt["dino_config"],"--bioclip-weights",opt["bio_weights"],
               "--bioclip-config",opt["bio_config"],"--knowledge",str(self.knowledge),
               "--species-ledger",str(self.ledger),"--ledger-sha256",self.ledger_pin,
               "--corpus-sha256",self.corpus_pin,"--usage",u.r.USAGE]
        stdout, stderr = io.StringIO(),io.StringIO()
        with patch.object(u.sys,"stdin",SimpleNamespace(isatty=lambda:False,buffer=io.BytesIO(image()))), \
                patch.object(u.dual,"run") as infer, contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            self.assertEqual(u.main(flags),0)
        infer.assert_not_called()
        self.assertEqual(json.loads(stdout.getvalue())["intake"]["status"],"review_required")
        self.assertNotIn(str(self.private),stdout.getvalue()+stderr.getvalue())
        self.assertNotIn("query_sha256",stdout.getvalue())
        stdout,stderr=io.StringIO(),io.StringIO()
        field_flags=flags+["--field-environment","surface_uncertain","--focal","unambiguous","--pose","lateral","--marker","absent","--query-box","0","0","1000","1000"]
        with patch.object(u.sys,"stdin",SimpleNamespace(isatty=lambda:False,buffer=io.BytesIO(image()))), \
                patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")), \
                patch.object(u.binding,"source_policy",side_effect=AssertionError("unexpected metadata")), \
                contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            self.assertEqual(u.main(field_flags),0)
        self.assertEqual(json.loads(stdout.getvalue())["reason"],"field_environment_not_declared_natural_underwater")
