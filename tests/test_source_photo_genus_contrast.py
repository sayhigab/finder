"""Offline synthetic CLI checks, not a biological validation or real model test."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from finder_audit import source_photo_genus_contrast as g
import test_source_photo_retrieval as fixture


def unit(i):
    x = np.zeros(g.b.FEATURES, dtype=np.float32)
    x[i] = 1
    return x


class GenusTests(unittest.TestCase):
    def test_fixed_tokenizer_and_vector_checks(self):
        self.assertEqual(g.GENERA, ("Abudefduf", "Acanthurus", "Chaetodon", "Haemulon", "Halichoeres",
                                   "Mugil", "Naso", "Scarus", "Sparisoma", "Stegastes"))
        self.assertEqual(g.PROMPTS, g.GENERA + tuple("a photo of "+x for x in g.GENERA))
        class Tokens:
            shape = (20, 77)
            dtype = "long"
            def min(self): return SimpleNamespace(item=lambda: 0)
            def max(self): return SimpleNamespace(item=lambda: 49407)
            def to(self, **kwargs):
                self.device = kwargs["device"]
                return self
        class Encoded:
            def detach(self): return self
            def cpu(self): return self
            def numpy(self): return np.stack([unit(i) for i in range(20)])
        tok = Tokens()
        def tokenize(prompts, **kwargs):
            self.assertEqual(prompts, list(g.PROMPTS))
            self.assertEqual(kwargs, {"context_length": 77})
            return tok
        def encode(tokens, **kwargs):
            self.assertIs(tokens, tok)
            self.assertEqual(tokens.device, "cpu")
            self.assertEqual(kwargs, {"normalize": True})
            return Encoded()
        torch = SimpleNamespace(inference_mode=contextlib.nullcontext, long="long")
        clip = SimpleNamespace(tokenize=tokenize)
        model = SimpleNamespace(encode_text=encode)
        np.testing.assert_array_equal(g.text_features(torch, clip, model), Encoded().numpy())
        tok.shape = (10, 77)
        with self.assertRaises(g.h.NasoFieldError):
            g.text_features(torch, clip, model)
        tok.shape = (20, 77); tok.dtype = "float"
        with self.assertRaises(g.h.NasoFieldError):
            g.text_features(torch, clip, model)

    def test_nominal_rank_and_exact_ties(self):
        text = np.stack([unit(i) for i in range(10)])
        ranking = g.nominal_ranking(unit(1), text)
        self.assertEqual(ranking[0], {"genus": "Acanthurus", "position": 1})
        self.assertEqual({x["position"] for x in ranking[1:]}, {2})
        self.assertEqual([x["genus"] for x in ranking[1:]], sorted(set(g.GENERA)-{"Acanthurus"}))
        self.assertEqual({x["position"] for x in g.nominal_ranking(unit(10), text)}, {1})
        for bad in (unit(1).astype(np.float64), np.zeros(g.b.FEATURES, dtype=np.float32),
                    np.full(g.b.FEATURES, np.nan, dtype=np.float32)):
            with self.assertRaises(g.h.NasoFieldError):
                g.nominal_ranking(bad, text)
        with self.assertRaises(g.h.NasoFieldError):
            g.nominal_ranking(unit(1), text[:-1])


class GenusCLI(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        raw = io.BytesIO()
        Image.new("RGB", (400, 240), (2, 4, 6)).save(raw, format="PNG")
        self.query = self.put("private-query.png", raw.getvalue())
        self.cfg = self.put("private-config.json", b'{}')
        self.weights = self.put("private-weights.bin", b"mock")
        self.flags = ["--private-root", str(self.root), "--query", "private-query.png",
                      "--query-sha256", self.query, "--bioclip-config", "private-config.json",
                      "--bioclip-weights", "private-weights.bin", "--usage", g.r.USAGE]
        self.flags += self.metadata()

    row = fixture.RetrievalTest.row
    jsonfile = fixture.RetrievalTest.jsonfile

    def metadata(self, *, held=False, alias=False, context=False):
        query = self.row(1, modality=g.r.UNLINKED_CONTEXT if context else "natural_underwater")
        query.update(sha256=self.query, bytes=(self.root/"private-query.png").stat().st_size,
                     file="private-query.png")
        rows = [query]
        if alias:
            other = self.row(2)
            other["duplicate_group"] = query["duplicate_group"] = "b"*64
            rows.append(other)
        pin = self.jsonfile("registry.json", {"schema": g.r.REGISTRY, "usage":g.r.USAGE,
                                                "rows":rows, "audit":{}})
        flags = ["--registry","registry.json","--registry-sha256",pin]
        flags = fixture.with_holds(self, flags, [rows[-1]] if held else [])
        return flags

    def put(self, name, data):
        path = self.root/name
        path.write_bytes(data)
        path.chmod(0o600)
        return hashlib.sha256(data).hexdigest()

    def call(self, flags=None, expect=0):
        out, err = io.StringIO(), io.StringIO()
        seen = []
        def descriptor(*args):
            for connect in (lambda: socket.create_connection(("127.0.0.1", 1)),
                            lambda: socket.socket().connect(("127.0.0.1", 1)),
                            lambda: socket.socket().connect_ex(("127.0.0.1", 1))):
                with self.assertRaises(RuntimeError): connect()
            seen.append(args[-1].size)
            return unit(len(seen)-1)
        with patch.object(g.b, "CONFIG_SHA256", self.cfg), patch.object(g.b, "WEIGHTS_SHA256", self.weights), \
                patch.object(g.b, "WEIGHTS_BYTES", 4), patch.object(g.b, "runtime", return_value=(None,None)) as rt, \
                patch.object(g.b, "load_bioclip", return_value=(None,None)) as load, \
                patch.object(g, "text_features", return_value=np.stack([unit(i%10) for i in range(20)])) as txt, \
                patch.object(g.b, "descriptor", side_effect=descriptor), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            status = g.main(flags or self.flags)
        self.assertEqual(status, expect)
        for secret in (str(self.root), "private-query", "private-config", "private-weights", self.query):
            self.assertNotIn(secret, out.getvalue()+err.getvalue())
        if expect:
            self.assertEqual(out.getvalue(), "")
            self.assertEqual((rt.call_count, load.call_count, txt.call_count, seen), (0,0,0,[]))
            return None
        self.assertEqual((rt.call_count, load.call_count, txt.call_count), (1,1,1))
        return json.loads(out.getvalue()), seen

    def test_whole_and_separate_crop_abstain(self):
        result, seen = self.call()
        self.assertEqual(seen, [(400,240)])
        self.assertEqual(result["status"], "abstain")
        self.assertEqual(result["rights_hold_manifest_sha256"], self.flags[-1])
        self.assertFalse(result["rights_authority_certified"])
        for k in ("confidence", "identified_taxon", "supported_taxonomic_rank"):
            self.assertIsNone(result[k])
        for k in ("model_eligible", "training_performed", "scientific_validation", "independence_certified",
                  "unknown_rejection_validated"):
            self.assertFalse(result[k])
        result, seen = self.call(self.flags+["--query-box", "100", "100", "900", "900"])
        self.assertEqual(seen, [(400,240), (320,192)])
        for i, view in enumerate(result["views"]):
            self.assertEqual(view["view"], ("whole", "manual_crop")[i])
            for fmt, ranking in zip(g.FORMATS, view["prompt_rankings"]):
                self.assertEqual(ranking["prompt_format"], fmt)
                self.assertEqual(len(ranking["ranking"]), 10)
                self.assertEqual(ranking["ranking"][0]["genus"], g.GENERA[i])
                self.assertTrue(all(set(x)=={"genus", "position"} for x in ranking["ranking"]))

    def test_bad_query_pins_crop_artifacts_and_link_stop_before_runtime(self):
        for box in (("-1","0","1000","1000"), ("10","10","20","20"), ("0","0","100","1000")):
            self.call(self.flags+["--query-box",*box], expect=2)
        flags = self.flags.copy(); flags[flags.index("--query-sha256")+1] = "a"*64
        self.call(flags, expect=2)
        self.put("private-config.json", b'[]')
        self.call(expect=2)
        self.put("private-config.json", b'{}')
        self.put("private-weights.bin", b"evil")
        self.call(expect=2)
        self.put("private-weights.bin", b"mock")
        os.link(self.root/"private-query.png", self.root/"linked.png")
        self.call(expect=2)
        (self.root/"linked.png").unlink()
        (self.root/"private-query.png").chmod(0o644)
        self.call(expect=2)


if __name__ == "__main__":
    unittest.main()
