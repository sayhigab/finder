"""Synthetic BioCLIP character-ranking tests, no model packages or real photos."""
import contextlib
import io
import json
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import patch, Mock

import numpy as np

from finder_audit import source_photo_bioclip_trait as t
import test_source_photo_parts as fixture
import test_source_photo_retrieval as retrieval_fixture


def unit(index):
    vec=np.zeros(t.b.FEATURES,dtype=np.float32);vec[index]=1
    return vec


class TraitTests(unittest.TestCase):
    def test_fixed_prompts_local_tokenizer_normalized_text(self):
        prompts=[text for _,_,a,b in t.CONTRASTS for _,text in (a,b)]
        self.assertEqual(len(prompts),4)
        self.assertEqual(len(set(prompts)),4)
        self.assertTrue(all("fish" in line and "Acanthurus" not in line for line in prompts))
        self.assertEqual(len(t.prompts_pin()),64)
        class Tokens:
            shape=(4,77)
            dtype="long"
            def min(self):return SimpleNamespace(item=lambda:0)
            def max(self):return SimpleNamespace(item=lambda:49407)
            def to(self,**kwargs):
                self.device=kwargs["device"]
                return self
        tokens=Tokens()
        def tokenize(texts,**kwargs):
            self.assertEqual(texts,prompts)
            self.assertEqual(kwargs,{"context_length":77})
            return tokens
        class Encoded:
            def detach(self):return self
            def cpu(self):return self
            def numpy(self):return np.stack([unit(i) for i in range(4)])
        def encode_text(given,**kwargs):
            self.assertIs(given,tokens)
            self.assertEqual(given.device,"cpu")
            self.assertEqual(kwargs,{"normalize":True})
            return Encoded()
        torch=SimpleNamespace(inference_mode=contextlib.nullcontext,long="long")
        clip=SimpleNamespace(tokenize=tokenize)
        model=SimpleNamespace(encode_text=encode_text)
        np.testing.assert_array_equal(t.text_features(torch,clip,model),np.stack([unit(i) for i in range(4)]))

    def test_two_nominal_orders_and_tie_unknown(self):
        text=np.stack([unit(0),unit(1)])
        a=t.alternatives("fixture",("one","two"),unit(0),text)
        b=t.alternatives("fixture",("one","two"),unit(1),text)
        self.assertEqual(a["ranking"],["one","two"])
        self.assertEqual(b["ranking"],["two","one"])
        self.assertIsNone(a["confirmed_state"])
        self.assertFalse(a["biological_character_confirmed"])
        self.assertEqual(a["state"],"unknown")
        tie=t.alternatives("fixture",("one","two"),unit(2),text)
        self.assertEqual(tie["status"],"inconclusive")
        self.assertEqual(tie["ranking"],[])
        self.assertEqual(tie["condition"],"equal_nominal_affinity")

    def test_invalid_descriptor_rejected(self):
        text=np.stack([unit(0),unit(1)])
        bad=[np.zeros(t.b.FEATURES,dtype=np.float32),np.ones(t.b.FEATURES,dtype=np.float32),unit(0).astype(np.float64),np.array([1.],dtype=np.float32)]
        for image in bad:
            self.assertRaises(t.h.NasoFieldError,t.alternatives,"fixture",("one","two"),image,text)


class TraitCLITest(unittest.TestCase):
    setUp=fixture.PartsTest.setUp
    put=fixture.PartsTest.put
    jsonfile=fixture.PartsTest.jsonfile
    row=fixture.PartsTest.row
    box=fixture.PartsTest.box
    setup_case=fixture.PartsTest.setup_case
    base=fixture.PartsTest.base
    review=fixture.PartsTest.review

    def flags(self,rows,reviews=None,token=None):
        flags,_=fixture.PartsTest.setup_regions(self,rows,reviews)
        flags=flags[:flags.index("--backbone")]
        config=self.jsonfile("bio-config.json",{"model_cfg":{},"preprocess_cfg":{}})
        raw=b"synthetic BioCLIP weights"
        weights=self.put("bio-weights.bin",raw)
        flags+=["--record-id",token or rows[0]["record_id"],"--bioclip-weights","bio-weights.bin",
                "--bioclip-config","bio-config.json","--usage",t.r.USAGE]
        return retrieval_fixture.with_holds(self, flags),(config,weights,len(raw))

    def call(self,flags,pins,good=True):
        out,err=io.StringIO(),io.StringIO()
        cfg,w,n=pins
        vectors=iter((unit(1),unit(2)))
        def feature(*args):
            with self.assertRaises(RuntimeError):
                socket.create_connection(("127.0.0.1",1))
            return next(vectors)
        with patch.object(t.b,"CONFIG_SHA256",cfg),patch.object(t.b,"WEIGHTS_SHA256",w),\
            patch.object(t.b,"WEIGHTS_BYTES",n),patch.object(t.b,"runtime",return_value=(object(),object())) as rt,\
            patch.object(t.b,"load_bioclip",return_value=(object(),object())) as load,\
            patch.object(t,"text_features",return_value=np.stack([unit(i) for i in range(4)])) as text,\
            patch.object(t.b,"descriptor",side_effect=feature) as encode,\
            contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=t.main(flags)
        self.assertEqual(status,0 if good else 2,err.getvalue())
        for secret in ("private1","Private Credit","museum.invalid","photo1.png","Acanthurus bahianus","Acanthurus chirurgus"):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        return (json.loads(out.getvalue()) if good else err.getvalue(),rt.call_count,load.call_count,
                text.call_count,encode.call_count)

    def test_nominal_rankings_no_species_scores_or_validation(self):
        row=self.row(1)
        flags,pins=self.flags([row])
        out,*calls=self.call(flags,pins)
        self.assertEqual(calls,[1,1,1,2])
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(out["rights_hold_manifest_sha256"], t.h._digest((self.root/"holds.json").read_bytes()))
        self.assertEqual(out["character_rankings"][0]["ranking"],["white_light_blue","yellow_orange"])
        self.assertEqual(out["character_rankings"][1]["ranking"],["orange_red","light_blue_white"])
        for k in ("biological_character_confirmed","attribute_validated","model_eligible","training_performed",
                  "scientific_validation","independence_certified","ground_truth_character_labels_supplied"):
            self.assertFalse(out[k])
        for k in ("confidence","identified_taxon","supported_taxonomic_rank"):self.assertIsNone(out[k])
        for character in out["character_rankings"]:
            self.assertEqual(character["state"],"unknown")
            self.assertEqual(set(character),{"character_id","status","condition","ranking","confirmed_state","state",
                                             "biological_character_confirmed"})

    def test_missing_or_uncertain_region_unknown_without_inference(self):
        row=self.row(1)
        for change in ("missing","mark","discordant","pixel"):
            review=self.review(row)
            if change=="missing":review["regions"].pop("caudal_posterior")
            elif change=="mark":review["regions"]["dorsal_margin"][0]["visible_label_or_marker"]="uncertain"
            elif change=="discordant":review["regions"]["dorsal_margin"][1]["box"]=[800,800,1000,1000]
            elif change=="pixel":
                for reader in review["regions"]["dorsal_margin"]:reader["box"]=[0,0,100,200]
            flags,pins=self.flags([row],[review])
            out,*calls=self.call(flags,pins)
            self.assertEqual(calls,[0,0,0,0])
            for result in out["character_rankings"]:
                self.assertEqual(result["status"],"inconclusive")
                self.assertEqual(result["ranking"],[])
                self.assertEqual(result["state"],"unknown")

    def test_tampered_pins_original_or_noneligible_record_block(self):
        row=self.row(1)
        flags,pins=self.flags([row])
        for param in ("--registry-sha256","--boxes-sha256","--regions-sha256"):
            bad=flags.copy();bad[bad.index(param)+1]="a"*64
            self.assertEqual(self.call(bad,pins,False)[1:],(0,0,0,0))
        bad=flags.copy();bad[bad.index("--record-id")+1]="unknown"
        self.assertEqual(self.call(bad,pins,False)[1:],(0,0,0,0))
        self.assertEqual(self.call(flags,("b"*64,pins[1],pins[2]),False)[1:],(0,0,0,0))
        self.put(row["file"],b"tampered original")
        self.assertEqual(self.call(flags,pins,False)[1:],(0,0,0,0))


if __name__=="__main__":
    unittest.main()
