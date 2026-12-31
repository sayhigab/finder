"""Synthetic-only dual query tests, no optional encoder dependencies."""
import contextlib
import io
import json
import socket
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from finder_audit import source_photo_dual_query as u
from finder_audit import source_photo_candidate_context as context
import test_source_photo_query as fixture


class DualQueryTest(unittest.TestCase):
    setUp=fixture.QueryTest.setUp
    put=fixture.QueryTest.put
    jsonfile=fixture.QueryTest.jsonfile
    row=fixture.QueryTest.row
    box=fixture.QueryTest.box
    setup_case=fixture.QueryTest.setup_case
    base=fixture.QueryTest.base

    def make(self, rows, known=None):
        flags,_=fixture.QueryTest.fixture(self,rows,known)
        flags[flags.index("--backbone")]="--dino-weights"
        flags[flags.index("--backbone-config")]="--dino-config"
        dino_config=self.jsonfile("config.json",u.h.EXPECTED_CONFIG)
        dino_raw=b"synthetic DINO weights"
        dino_pin=self.put("weights.safetensors",dino_raw)
        bio_cfg=self.jsonfile("bio-config.json",{"model_cfg":{},"preprocess_cfg":{}})
        bio_raw=b"synthetic BioCLIP weights"
        bio_pin=self.put("bio-weights.bin",bio_raw)
        flags += ["--bioclip-weights","bio-weights.bin","--bioclip-config","bio-config.json"]
        return flags,(dino_config,dino_pin,len(dino_raw),bio_cfg,bio_pin,len(bio_raw))

    def call(self, flags, pins, good=True, same=False, crop=False, fail_dino=False):
        out,err=io.StringIO(),io.StringIO()
        dc,dw,dn,bc,bw,bn=pins
        def encoder(reverse):
            count=0
            def encode(*args):
                nonlocal count
                with self.assertRaises(RuntimeError):
                    socket.create_connection(("127.0.0.1",1))
                idx=count//(2 if crop else 1)
                count+=1
                # Query points at x. Refs 1/2 match DINO, 3/4 match BioCLIP.
                match=(idx==0 or (idx in (3,4) if reverse else idx in (1,2)))
                return np.array([1.,0.] if match else [0.,1.])
            return encode
        with patch.object(u.q,"CONFIG_SHA256",dc),patch.object(u.h,"BACKBONE_SHA256",dw),\
                patch.object(u.h,"BACKBONE_BYTES",dn),patch.object(u.b,"CONFIG_SHA256",bc),\
                patch.object(u.b,"WEIGHTS_SHA256",bw),patch.object(u.b,"WEIGHTS_BYTES",bn),\
                patch.object(u.b,"runtime",return_value=(object(),object())) as rt,\
                patch.object(u.b,"load_bioclip",return_value=(object(),object())) as bio_load,\
                patch.object(u.b,"descriptor",side_effect=encoder(not same)) as bio,\
                patch.object(u.h,"load_backbone_bytes",return_value=object(),\
                             side_effect=RuntimeError("private mock failure") if fail_dino else None) as dino_load,\
                patch.object(u.d,"_dino_descriptor",side_effect=encoder(False)) as dino,\
                contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=u.main(flags)
        self.assertEqual(status,0 if good else 2,err.getvalue())
        for secret in ("private1","Private Credit","museum.invalid","photo1.png","query.png","private mock failure"):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        if not good:
            self.assertEqual(out.getvalue(),"")
        return (json.loads(out.getvalue()) if good else err.getvalue(),rt.call_count,bio_load.call_count,
                bio.call_count,dino_load.call_count,dino.call_count)

    def test_stdin_flows_through_real_json_context_without_query_file(self):
        flags,pins=self.make(self.base())
        path=self.root/"query.png"
        raw=path.read_bytes()
        path.unlink()
        for option in ("--query","--query-sha256"):
            idx=flags.index(option)
            del flags[idx:idx+2]
        flags += ["--query-stdin","--copy-guard","off"]
        before=set(self.root.iterdir())
        fake=SimpleNamespace(buffer=io.BytesIO(raw),isatty=lambda:False)
        with patch.object(u.sys,"stdin",fake):
            out,*_=self.call(flags,pins)
        self.assertEqual(context.nominal_names(out),["Acanthurus bahianus","Acanthurus chirurgus"])
        self.assertEqual(set(self.root.iterdir()),before)
        self.assertNotIn("query_sha256",out)
        fake=SimpleNamespace(buffer=io.BytesIO(raw),isatty=lambda:False)
        with patch.object(u.sys,"stdin",fake):
            self.call(flags+["--query-sha256","a"*64],pins,good=False)

    def test_current_hold_applied_before_encoder_and_copy_screen(self):
        from finder_audit import source_photo_rights_hold as rights
        rows=self.base()+[self.row(5)]
        held=rows[-1]
        flags,pins=self.make(rows)
        reg_pin=flags[flags.index("--registry-sha256")+1]
        hold_obj={"schema":rights.SCHEMA,"usage":u.r.USAGE,"registry_sha256":reg_pin,
                  "holds":[{"record_id":held["record_id"],"original_sha256":held["sha256"],
                            "reason":"conflicting_license","evidence_urls":["https://museum.invalid/rights"],
                            "note":"Fixture hold"}]}
        hold_pin=self.jsonfile("hold.json",hold_obj)
        flags += ["--holds","hold.json","--holds-sha256",hold_pin]
        old_inspect=u.r.image_info
        def spy(raw):
            self.assertNotEqual(u.h._digest(raw),held["sha256"])
            return old_inspect(raw)
        with patch.object(u.r,"image_info",side_effect=spy),patch.object(u.guard,"screen",wraps=u.guard.screen) as screen:
            _,*calls=self.call(flags,pins,good=False)
            self.assertEqual(calls,[0,0,0,0,0])
            screen.assert_not_called()
            boxpath=self.root/"boxes.json"
            box_obj=json.loads(boxpath.read_bytes())
            box_obj["rows"]=[x for x in box_obj["rows"] if x["record_id"]!=held["record_id"]]
            flags[flags.index("--boxes-sha256")+1]=self.jsonfile("boxes.json",box_obj)
            out,*calls=self.call(flags,pins)
            self.assertEqual(out["reviewed_gallery_assets"],4)
            self.assertEqual(calls,[1,1,5,1,5])
            saved_sha=flags[flags.index("--query-sha256")+1]
            raw=(self.root/held["file"]).read_bytes()
            flags[flags.index("--query-sha256")+1]=self.put("query.png",raw)
            _,*calls=self.call(flags,pins,good=False)
            self.assertEqual(calls,[0,0,0,0,0])
            self.assertNotEqual(saved_sha,held["sha256"])

    def test_copy_guard_withholds_nominal_suggestions(self):
        from PIL import Image, ImageOps
        rows = self.base()
        flags, pins = self.make(rows)
        with Image.open(self.root / rows[0]["file"]) as original:
            buf = io.BytesIO()
            ImageOps.mirror(original).save(buf, format="JPEG", quality=80)
        pin = self.put("query.png", buf.getvalue())
        self.assertNotEqual(pin, rows[0]["sha256"])
        flags[flags.index("--query-sha256") + 1] = pin
        out, *calls = self.call(flags + ["--copy-guard", "hash"], pins)
        self.assertTrue(all(call == 0 for call in calls))
        self.assertEqual(out["reason"], "digital_copy_candidate_review_required")
        self.assertEqual(out["copy_screen"]["status"], "review_required")
        self.assertGreaterEqual(out["copy_screen"]["candidate_reference_assets"], 1)
        self.assertEqual(out["candidate_reference_assets"], 0)
        self.assertEqual(out["status"], "abstain")
        self.assertFalse(out["independence_certified"])
        self.assertEqual(out["candidates"], {"dinov2_frozen": [], "bioclip_frozen": []})
        self.assertEqual(context.nominal_names(out), [])

    def test_disagreement_separate_lists_no_scores(self):
        flags,pins=self.make(self.base())
        out,rt,bl,bf,dl,df=self.call(flags,pins)
        self.assertEqual((rt,bl,bf,dl,df),(1,1,5,1,5))
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(out["reason"],"unknown_rejection_not_validated")
        self.assertTrue(out["control_missing"])
        self.assertEqual(out["origin"],"unknown_not_certified")
        self.assertEqual(out["candidates"]["dinov2_frozen"][0]["taxon_name"],"Acanthurus bahianus")
        self.assertEqual(out["candidates"]["bioclip_frozen"][0]["taxon_name"],"Acanthurus chirurgus")
        self.assertEqual(out["agreement"],{"status":"top_nominal_different","shared_nominal_candidates_count":2})
        self.assertEqual(context.nominal_names(out), ["Acanthurus bahianus", "Acanthurus chirurgus"])
        for result in out["candidates"].values():
            self.assertEqual(len(result),2)
            for item in result:self.assertEqual(set(item),{"taxon_name","rank","role"})
        for flag in ("model_eligible","training_performed","scientific_validation",
                     "independence_certified","unknown_rejection_validated"):
            self.assertFalse(out[flag])
        for key in ("confidence","supported_taxonomic_rank","identified_taxon"):
            self.assertIsNone(out[key])
        self.assertEqual(out["pretraining_overlap"],"unknown_not_certified")

    def test_same_top_with_control_is_not_rank_support(self):
        flags,pins=self.make(self.base()+[self.row(5,"tractus")])
        flags+=["--top-k","4","--query-box","100","100","900","900"]
        out,_,_,bf,_,df=self.call(flags,pins,same=True,crop=True)
        self.assertEqual((bf,df),(12,12))
        self.assertEqual(out["agreement"]["status"],"top_nominal_same")
        self.assertEqual(out["view_rule"],"whole_and_manual_crop_equal_weight")
        self.assertEqual(out["agreement"]["shared_nominal_candidates_count"],3)
        self.assertFalse(out["control_missing"])
        self.assertEqual(out["reason"],"unknown_rejection_not_validated")
        self.assertIsNone(out["supported_taxonomic_rank"])
        self.assertFalse(out["unknown_rejection_validated"])
        self.assertEqual(out["status"],"abstain")
        self.assertTrue(any(x["role"]=="control_distractor" for x in out["candidates"]["bioclip_frozen"]))

    def test_known_query_excluded_for_both_and_insufficient(self):
        rows=self.base()
        rows[1]["photo_credit"]="PRIVATE CREDIT 1"
        flags,pins=self.make(rows,known=rows[0])
        out,*calls=self.call(flags,pins)
        self.assertEqual(calls,[0,0,0,0,0])
        self.assertEqual(out["origin"],"known_bytes_source_groups_excluded")
        self.assertEqual(out["excluded_gallery_assets"],2)
        self.assertEqual(out["supported_target_taxa"],1)
        self.assertEqual(out["reason"],"insufficient_gallery_support")
        self.assertEqual(out["candidates"],{"dinov2_frozen":[],"bioclip_frozen":[]})
        self.assertEqual(out["agreement"]["status"],"not_applicable")

    def test_known_bytes_unknown_provenance_blocks_both(self):
        rows=self.base()
        rows[0]["source_event"]=None
        flags,pins=self.make(rows,known=rows[0])
        out,*calls=self.call(flags,pins)
        self.assertEqual(calls,[0,0,0,0,0])
        self.assertEqual(out["origin"],"known_bytes_provenance_missing")
        self.assertEqual(out["candidate_reference_assets"],0)
        self.assertEqual(out["agreement"]["status"],"not_applicable")

    def test_tamper_every_model_artifact_before_runtime(self):
        flags,pins=self.make(self.base())
        for i in (0,1,3,4): # model and config SHA of both encoders
            fake=list(pins);fake[i]="a"*64
            self.assertEqual(self.call(flags,tuple(fake),good=False)[1:],(0,0,0,0,0))
        for i in (2,5):
            fake=list(pins);fake[i]+=1
            self.assertEqual(self.call(flags,tuple(fake),good=False)[1:],(0,0,0,0,0))
        for param in ("--query-sha256","--boxes-sha256","--registry-sha256"):
            fake=flags.copy();fake[fake.index(param)+1]="b"*64
            self.assertEqual(self.call(fake,pins,good=False)[1:],(0,0,0,0,0))

    def test_second_encoder_failure_no_partial_output(self):
        flags,pins=self.make(self.base())
        self.assertEqual(self.call(flags,pins,good=False,fail_dino=True)[1:],(1,1,5,1,0))

    def test_top_k_cap_each_list(self):
        flags,pins=self.make(self.base())
        out,*_=self.call(flags+["--top-k","1"],pins)
        self.assertEqual(out["agreement"]["shared_nominal_candidates_count"],0)
        self.assertEqual(out["agreement"]["status"],"top_nominal_different")
        self.assertEqual(len(out["candidates"]["dinov2_frozen"]),1)
        self.assertEqual(len(out["candidates"]["bioclip_frozen"]),1)


if __name__=="__main__":
    unittest.main()
