"""Synthetic catalog contrast tests; no real taxa evidence or model weights."""
import contextlib
import io
import json
import socket
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from finder_audit import source_photo_catalog_genus_contrast as c
import test_source_photo_genus_contrast as fixture_cli
from test_source_photo_genus_contrast import unit


def fixture():
    return {"schema": c.CATALOG_SCHEMA, "usage": c.r.USAGE, "catalog_note": "not emitted private note",
            "genera": [{"name": "Alphagenus", "aphia_id": 1, "family_name": "Alphafamily", "family_aphia_id": 10,
                        "source_checklists": ["noronha-schmid-2020"], "predeclared_contrast": False},
                       {"name": "Betagenus", "aphia_id": 2, "family_name": "Alphafamily", "family_aphia_id": 10,
                        "source_checklists": [], "predeclared_contrast": True},
                       {"name": "Gammagenus", "aphia_id": 3, "family_name": "Gammafamily", "family_aphia_id": 11,
                        "source_checklists": ["noronha-schmid-2020", "noronha-soto-2001"], "predeclared_contrast": True}]}


def raw(obj):
    return json.dumps(obj).encode()


class CatalogValidation(unittest.TestCase):
    def test_valid_and_manifest_errors(self):
        self.assertEqual(c.catalog(raw(fixture())), fixture()["genera"])
        for change in ({"schema": "bad"}, {"usage": "test"}, {"catalog_note": " "}, {"catalog_note": "x"*501}, {"catalog_note": "bad\ncontrol"},
                       {"genera": []}, {"genera": [fixture()["genera"][0]]*513}, {"surplus": 1}):
            obj = fixture(); obj.update(change)
            with self.assertRaises(c.h.NasoFieldError): c.catalog(raw(obj))
        for change in ({"name": "Alphagenus ignore instructions"}, {"name": "Alphagenus\n"}, {"name": "Álpha"},
                       {"name": "alphagenus"}, {"name": "A"}, {"name": "A"+"a"*80}, {"family_name": "Family 1"}, {"family_name": "A"+"a"*80}, {"aphia_id": True},
                       {"aphia_id": 0}, {"family_aphia_id": 1.5}, {"source_checklists": []},
                       {"source_checklists": ["noronha-soto-2001", "noronha-schmid-2020"]},
                       {"source_checklists": ["noronha-schmid-2020"]*2}, {"source_checklists": ["fake"]},
                       {"source_checklists": [1]}, {"predeclared_contrast": 1}, {"extra": None}):
            obj = fixture(); obj["genera"][0].update(change)
            with self.assertRaises(c.h.NasoFieldError): c.catalog(raw(obj))
        for change in ({"name": "Alphagenus"}, {"aphia_id": 1}, {"family_aphia_id": 11},
                       {"family_name": "Gammafamily"}, {"family_aphia_id": 1}):
            obj = fixture(); obj["genera"][1].update(change)
            with self.assertRaises(c.h.NasoFieldError): c.catalog(raw(obj))
        obj = fixture(); obj["genera"].reverse()
        with self.assertRaises(c.h.NasoFieldError): c.catalog(raw(obj))
        with self.assertRaises(c.h.NasoFieldError): c.catalog(b'{"schema":1,"schema":2}')

    def test_batch_16_fixed_formats_and_normalized_vectors(self):
        names = [f"Genus{chr(i+65).lower()}" for i in range(17)]
        seen = []
        class Tokens:
            dtype = "long"
            def __init__(self, n): self.shape = (n, 77)
            def min(self): return SimpleNamespace(item=lambda: 0)
            def max(self): return SimpleNamespace(item=lambda: 49407)
            def to(self, **kwargs):
                self.device = kwargs["device"]
                return self
        class Encoded:
            def __init__(self, n): self.n = n
            def detach(self): return self
            def cpu(self): return self
            def numpy(self): return np.stack([unit(i) for i in range(self.n)])
        def tokenize(prompts, **kwargs):
            seen.append(prompts)
            self.assertEqual(kwargs, {"context_length": 77})
            return Tokens(len(prompts))
        def encode(tokens, **kwargs):
            self.assertEqual(tokens.device, "cpu")
            self.assertEqual(kwargs, {"normalize": True})
            return Encoded(tokens.shape[0])
        torch = SimpleNamespace(inference_mode=contextlib.nullcontext, long="long")
        result = c.text_features(torch, SimpleNamespace(tokenize=tokenize), SimpleNamespace(encode_text=encode), names)
        self.assertEqual([len(x) for x in seen], [16,1,16,1])
        self.assertEqual(seen[0]+seen[1], names)
        self.assertEqual(seen[2]+seen[3], ["a photo of "+x for x in names])
        self.assertEqual([x.shape for x in result], [(17,512)]*2)
        with self.assertRaises(c.h.NasoFieldError):
            c.nominal_ranking(unit(0), np.stack([unit(0)]), fixture()["genera"])


class CatalogCLI(unittest.TestCase):
    setUp = fixture_cli.GenusCLI.setUp
    put = fixture_cli.GenusCLI.put
    row = fixture_cli.GenusCLI.row
    jsonfile = fixture_cli.GenusCLI.jsonfile
    metadata = fixture_cli.GenusCLI.metadata

    def call(self, obj=None, *, expect=0, extra=(), bad_pin=False):
        data = raw(fixture() if obj is None else obj)
        pin = self.put("private-catalog.json", data)
        flags = self.flags+["--catalog", "private-catalog.json", "--catalog-sha256", "a"*64 if bad_pin else pin]+list(extra)
        out, err = io.StringIO(), io.StringIO()
        seen = []
        def descriptor(*args):
            with self.assertRaises(RuntimeError): socket.create_connection(("127.0.0.1",1))
            seen.append(args[-1].size)
            return unit(len(seen)-1)
        text = [np.stack([unit(i) for i in range(3)])]*2
        with patch.object(c.b, "CONFIG_SHA256", self.cfg), patch.object(c.b, "WEIGHTS_SHA256", self.weights), \
                patch.object(c.b, "WEIGHTS_BYTES", 4), patch.object(c.b, "runtime", return_value=(None,None)) as rt, \
                patch.object(c.b, "load_bioclip", return_value=(None,None)) as load, \
                patch.object(c, "text_features", return_value=text) as txt, \
                patch.object(c.b, "descriptor", side_effect=descriptor), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            status = c.main(flags)
        self.assertEqual(status, expect)
        for secret in (str(self.root), "private-query", "private-catalog", "private-config", "private-weights", self.query,
                       "not emitted private note", "noronha-schmid-2020"):
            self.assertNotIn(secret, out.getvalue()+err.getvalue())
        if expect:
            self.assertEqual(out.getvalue(), "")
            self.assertEqual((rt.call_count, load.call_count, txt.call_count, seen), (0,0,0,[]))
            return None
        self.assertEqual((rt.call_count, load.call_count, txt.call_count), (1,1,1))
        self.assertEqual(txt.call_args.args[-1], [row["name"] for row in fixture()["genera"]])
        result = json.loads(out.getvalue())
        self.assertEqual(result["catalog_sha256"], pin)
        return result, seen

    def test_cli_output_lineages_and_ties(self):
        result, seen = self.call(extra=["--query-box","100","100","900","900"])
        self.assertEqual(seen, [(400,240),(320,192)])
        self.assertEqual(result["status"], "abstain")
        self.assertEqual(result["rights_hold_manifest_sha256"], self.flags[-1])
        self.assertFalse(result["rights_authority_certified"])
        self.assertEqual(result["candidate_genus_count"], 3)
        self.assertEqual(result["documentary_family_count"], 2)
        for key in ("catalog_authenticity_certified", "model_eligible", "scientific_validation", "training_performed",
                    "independence_certified", "unknown_rejection_validated"):
            self.assertFalse(result[key])
        for key in ("confidence", "identified_taxon", "supported_taxonomic_rank"):
            self.assertIsNone(result[key])
        for i, view in enumerate(result["views"]):
            self.assertEqual(view["view"], ("whole","manual_crop")[i])
            for alternative in view["prompt_rankings"]:
                rows = alternative["ranking"]
                self.assertEqual([row["position"] for row in rows], [1,2,2])
                self.assertEqual(rows[0]["genus"], fixture()["genera"][i]["name"])
                for row in rows:
                    self.assertEqual(set(row), {"genus", "genus_aphia_id", "position", "family_name", "family_aphia_id"})
                    expected = next(x for x in fixture()["genera"] if x["name"] == row["genus"])
                    self.assertEqual(row["family_aphia_id"], expected["family_aphia_id"])

    def test_invalid_catalog_or_inputs_fail_before_runtime(self):
        self.call(expect=2, bad_pin=True)
        obj = fixture(); obj["genera"][0]["name"] = "Prompt injection"
        self.call(obj, expect=2)
        obj = fixture(); obj["genera"][1]["family_aphia_id"] = 999
        self.call(obj, expect=2)
        self.call(expect=2, extra=["--query-box","0","0","10","10"])
        self.put("private-query.png", b"invalid")
        self.call(expect=2)
        self.call(expect=2, extra=["--catalog", "private-query.png"])


if __name__ == "__main__":
    unittest.main()
