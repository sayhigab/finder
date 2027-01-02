"""Synthetic contracts for the explicit ORT-only query, no source data."""
import builtins
import contextlib
import io
import json
import unittest
from unittest.mock import patch
import importlib.util

import numpy as np
from PIL import Image, ImageOps

from finder_audit import source_photo_query as q, source_photo_dino_onnx as o
import test_source_photo_query as existing
from test_source_photo_retrieval import with_holds


class OnnxQueryTest(unittest.TestCase):
    setUp = existing.QueryTest.setUp
    put = existing.QueryTest.put
    jsonfile = existing.QueryTest.jsonfile
    row = existing.QueryTest.row
    box = existing.QueryTest.box
    setup_case = existing.QueryTest.setup_case
    fixture = existing.QueryTest.fixture
    base = existing.QueryTest.base

    def flags(self, rows=None, holds=()):
        rows = self.base() if rows is None else rows
        flags, cfg = self.fixture(rows, boxes=[self.box(r) for r in rows if r not in holds])
        for key in ("--backbone","--backbone-config"):
            i=flags.index(key)
            del flags[i:i+2]
        flags=with_holds(self,flags,holds)
        pin=self.put("graph.onnx",b"synthetic graph")
        return flags+["--onnx-graph","graph.onnx"],pin

    def call(self,flags,pin,*,good=True,guard_mock=True):
        stdout,stderr=io.StringIO(),io.StringIO()
        original_import=builtins.__import__
        def only_ort(name,*args,**kwargs):
            if name.split(".")[0] in ("torch","torchvision","transformers","safetensors","onnx"):
                raise AssertionError("Heavy backend imported")
            return original_import(name,*args,**kwargs)
        mock_result={"mode":"hash_geometry","status":"no_candidates"}
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(o,"GRAPH_BYTES",len(b"synthetic graph")))
            stack.enter_context(patch.object(o,"GRAPH_SHA256",pin))
            mocked=stack.enter_context(patch.object(o,"DinoOnnxEncoder"))
            mocked.return_value.descriptor.return_value=np.ones(3)/np.sqrt(3)
            stack.enter_context(patch.object(builtins,"__import__",side_effect=only_ort))
            if guard_mock:
                stack.enter_context(patch.object(q.guard,"screen",return_value=mock_result))
                stack.enter_context(patch.object(q.guard,"screen_context",return_value=None))
            stack.enter_context(contextlib.redirect_stdout(stdout))
            stack.enter_context(contextlib.redirect_stderr(stderr))
            status=q.main(flags)
        self.assertEqual(status,0 if good else 2,stderr.getvalue())
        for secret in ("private1","museum.invalid","Private Credit","query.png","photo1.png"):
            self.assertNotIn(secret,stdout.getvalue()+stderr.getvalue())
        return (json.loads(stdout.getvalue()) if good else None,mocked.call_count,mocked.return_value.descriptor.call_count)

    def test_onnx_no_torch_and_default_guard(self):
        flags,pin=self.flags()
        result,loads,descriptors=self.call(flags,pin)
        self.assertEqual((loads,descriptors),(1,5))
        self.assertEqual(result["status"],"abstain")
        self.assertIsNone(result["confidence"])
        self.assertEqual(result["encoder"]["backend"],"onnx_fp32_cpu")
        self.assertEqual(result["encoder"]["graph_sha256"],pin)
        self.assertEqual(result["copy_screen"]["mode"],"hash_geometry")

    def test_bad_graph_and_mixed_or_weaker_backend_rejected(self):
        flags,pin=self.flags()
        for extra in (["--copy-guard","off"],["--copy-guard","hash"],
                      ["--backbone-config","config.json"]):
            self.assertEqual(self.call(flags+extra,pin,good=False)[1:],(0,0))
        self.assertEqual(self.call(flags,"0"*64,good=False)[1:],(0,0))
        no_hold=list(flags)
        for key in ("--holds","--holds-sha256"):
            i=no_hold.index(key);del no_hold[i:i+2]
        self.assertEqual(self.call(no_hold,pin,good=False)[1:],(0,0))
        self.put("graph.onnx",b"x")
        self.assertEqual(self.call(flags,pin,good=False)[1:],(0,0))

    def test_insufficient_support_never_constructs_runtime(self):
        flags,pin=self.flags([self.row(1),self.row(2)])
        result,*counts=self.call(flags,pin)
        self.assertEqual(counts,[0,0])
        self.assertEqual(result["reason"],"insufficient_gallery_support")
        self.assertEqual(result["candidates"],[])

    def test_held_query_blocked_before_decode(self):
        rows=self.base()
        held=self.row(5,modality="natural_underwater_school_context")
        flags,pin=self.flags(rows+[held],holds=[held])
        flags[flags.index("--query-sha256")+1]=self.put("query.png",(self.root/held["file"]).read_bytes())
        with patch.object(q.v,"_image",side_effect=AssertionError("held decoded")):
            self.assertEqual(self.call(flags,pin,good=False)[1:],(0,0))

    @unittest.skipUnless(importlib.util.find_spec("cv2"),"optional geometry extra")
    def test_real_mirrored_copy_never_constructs_runtime(self):
        rows=self.base()
        flags,pin=self.flags(rows)
        with Image.open(self.root/rows[0]["file"]) as im:
            stream=io.BytesIO()
            ImageOps.mirror(im).save(stream,"JPEG",quality=85)
        flags[flags.index("--query-sha256")+1]=self.put("query.png",stream.getvalue())
        result,*counts=self.call(flags,pin,guard_mock=False)
        self.assertEqual(counts,[0,0])
        self.assertEqual(result["reason"],"digital_copy_candidate_review_required")
        self.assertEqual(result["candidates"],[])
