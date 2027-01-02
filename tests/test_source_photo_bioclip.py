"""Synthetic-only BioCLIP CLI and restricted-loader tests without torch/OpenCLIP."""
from collections import OrderedDict
import contextlib
import io
import json
import socket
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch, Mock

import numpy as np

from finder_audit import source_photo_bioclip as b
import test_source_photo_retrieval as fixture


class LoaderTest(unittest.TestCase):
    class Tensor:
        def __init__(self, device="cpu"):
            self.device=SimpleNamespace(type=device)

    def fake(self, state, unsafe=None, uncleared=False):
        serialization=SimpleNamespace(clear_safe_globals=Mock(),
            get_safe_globals=Mock(return_value=[object()] if uncleared else []),
            get_unsafe_globals_in_checkpoint=Mock(return_value=[] if unsafe is None else unsafe))
        def load(stream, **kwargs):
            self.assertEqual(stream.tell(),0)
            self.assertEqual(stream.read(),b"synthetic weights")
            self.assertEqual(kwargs,{"weights_only":True,"map_location":"cpu"})
            return state
        return SimpleNamespace(serialization=serialization, Tensor=self.Tensor, load=Mock(side_effect=load))

    def test_tensor_only_safe_load(self):
        state=OrderedDict({"weight":self.Tensor()})
        torch=self.fake(state)
        self.assertIs(b.restricted_state(torch,b"synthetic weights"),state)
        torch.serialization.clear_safe_globals.assert_called_once()
        torch.serialization.get_unsafe_globals_in_checkpoint.assert_called_once()
        torch.load.assert_called_once()

    def test_unsafe_globals_abort_before_load(self):
        for torch in (self.fake({"w":self.Tensor()},unsafe=["synthetic.bad"]),
                      self.fake({"w":self.Tensor()},uncleared=True)):
            with self.assertRaises(b.h.NasoFieldError):
                b.restricted_state(torch,b"synthetic weights")
            torch.load.assert_not_called()

    def test_reject_nested_non_tensor_non_cpu_and_nonstring(self):
        for state in ({}, {"w":{"nested":self.Tensor()}}, {"w":"not tensor"},
                      {"w":self.Tensor("cuda")}, {1:self.Tensor()}, ["not dict"]):
            with self.subTest(state_type=type(state)):
                torch=self.fake(state)
                with self.assertRaises(b.h.NasoFieldError):
                    b.restricted_state(torch,b"synthetic weights")

    def test_runtime_rejects_wrong_version_before_threads(self):
        torch=SimpleNamespace(__version__="2.5.1+cpu",version=SimpleNamespace(cuda=None,hip=None),
                              set_num_threads=Mock(),set_num_interop_threads=Mock())
        with patch.dict(sys.modules,{"torch":torch,"open_clip":SimpleNamespace(__version__=b.OPENCLIP_VERSION),
                                     "torchvision":SimpleNamespace(__version__=b.VISION_VERSION)}):
            with self.assertRaises(b.h.NasoFieldError):
                b.runtime()
        torch.set_num_threads.assert_not_called()

    def test_no_fallback_on_weights_only_exception(self):
        torch=self.fake({"w":self.Tensor()})
        torch.load.side_effect=b.UnpicklingError("synthetic rejection")
        with self.assertRaises(b.UnpicklingError):
            b.restricted_state(torch,b"synthetic weights")
        self.assertEqual(torch.load.call_count,1)


class CLITest(unittest.TestCase):
    setUp=fixture.RetrievalTest.setUp
    put=fixture.RetrievalTest.put
    jsonfile=fixture.RetrievalTest.jsonfile
    row=fixture.RetrievalTest.row
    box=fixture.RetrievalTest.box
    setup_case=fixture.RetrievalTest.setup_case

    def setup_bio(self,rows):
        flags,_,_=self.setup_case(rows)
        config=self.jsonfile("bio-config.json",{"model_cfg":{},"preprocess_cfg":{}})
        raw=b"synthetic weights"
        weights=self.put("bio-weights.bin",raw)
        flags += ["--bioclip-weights","bio-weights.bin","--bioclip-config","bio-config.json","--usage",b.r.USAGE]
        return fixture.with_holds(self, flags), config, weights, len(raw)

    def call(self,flags,config,weights,n,good=True,dino_cfg=None):
        out,err=io.StringIO(),io.StringIO()
        def encode(torch, model, transform, image):
            with self.assertRaises(RuntimeError):
                socket.create_connection(("127.0.0.1",1))
            return np.ones(3)/np.sqrt(3)
        with patch.object(b,"CONFIG_SHA256",config),patch.object(b,"WEIGHTS_SHA256",weights),\
                patch.object(b,"WEIGHTS_BYTES",n),patch.object(b,"runtime",return_value=(object(),object())) as rt,\
                patch.object(b,"load_bioclip",return_value=(object(),object())) as load,\
                patch.object(b,"descriptor",side_effect=encode) as feature,\
                patch.object(b,"DINO_CONFIG_SHA256",dino_cfg),\
                patch.object(b.h,"_validate_backbone_config_bytes"),patch.object(b.h,"_validate_backbone_weight_bytes"),\
                patch.object(b.h,"load_backbone_bytes",return_value=object()) as dino_load,\
                patch.object(b.d,"_dino_descriptor",return_value=np.ones(3)/np.sqrt(3)) as dino_feature,\
                contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=b.main(flags)
        self.assertEqual(status,0 if good else 2,err.getvalue())
        for secret in ("private1","Private Credit","museum.invalid","photo1.png"):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        return (json.loads(out.getvalue()) if good else err.getvalue(),rt.call_count,load.call_count,
                feature.call_count,dino_load.call_count,dino_feature.call_count)

    def test_same_gallery_without_dino(self):
        rows=[self.row(1),self.row(2),self.row(3,"chirurgus"),self.row(4,"chirurgus"),self.row(5,"tractus")]
        flags,cfg,w,n=self.setup_bio(rows)
        out,rt,load,feature,dino_load,dino_feature=self.call(flags,cfg,w,n)
        self.assertEqual((rt,load,feature,dino_load,dino_feature),(1,1,10,0,0))
        self.assertEqual(out["supported_queries"],4)
        self.assertEqual(out["rights_hold_manifest_sha256"], b.h._digest((self.root/"holds.json").read_bytes()))
        self.assertEqual(out["control_assets"],1)
        self.assertEqual(out["pretraining_overlap"],"unknown_not_certified")
        self.assertIsNone(out["confidence"])
        self.assertFalse(out["scientific_validation"])
        self.assertIsNone(out["dinov2"])
        for view in ("whole","crop"):
            self.assertEqual(set(out["comparisons"][view]),{"bioclip_frozen"})
            self.assertEqual(out["comparisons"][view]["bioclip_frozen"]["supported_queries"],4)

    def test_optional_dino_has_same_denominator_and_gate(self):
        rows=[self.row(1),self.row(2),self.row(3,"chirurgus"),self.row(4,"chirurgus")]
        rows[0]["source_event"]=rows[1]["source_event"]
        flags,cfg,w,n=self.setup_bio(rows)
        dp=self.put("dino-config.json",b"synthetic DINO config")
        self.put("dino-weights.bin",b"synthetic DINO weights")
        extra=["--dino-weights","dino-weights.bin","--dino-config","dino-config.json"]
        out,_,_,feature,load,dino_feature=self.call(flags+extra,cfg,w,n,dino_cfg=dp)
        self.assertEqual((feature,load,dino_feature),(8,1,8))
        self.assertEqual(out["supported_queries"],2)
        for view in ("whole","crop"):
            self.assertEqual(set(out["comparisons"][view]),{"bioclip_frozen","dinov2_frozen"})
            self.assertTrue(all(x["supported_queries"]==2 for x in out["comparisons"][view].values()))
        self.assertEqual(self.call(flags+extra[:2],cfg,w,n,good=False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(flags+extra,cfg,w,n,good=False,dino_cfg="f"*64)[1:],(0,0,0,0,0))

    def test_tampered_artifact_or_pins_before_runtime(self):
        flags,cfg,w,n=self.setup_bio([self.row(1)])
        self.assertEqual(self.call(flags,"a"*64,w,n,good=False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(flags,cfg,"b"*64,n,good=False)[1:],(0,0,0,0,0))
        self.assertEqual(self.call(flags,cfg,w,n+1,good=False)[1:],(0,0,0,0,0))
        bad=flags.copy();bad[bad.index("--boxes-sha256")+1]="c"*64
        self.assertEqual(self.call(bad,cfg,w,n,good=False)[1:],(0,0,0,0,0))

    def test_tampered_private_original_before_runtime(self):
        row=self.row(1)
        flags,cfg,w,n=self.setup_bio([row])
        self.put(row["file"],b"tampered")
        self.assertEqual(self.call(flags,cfg,w,n,good=False)[1:],(0,0,0,0,0))


if __name__=="__main__":
    unittest.main()
