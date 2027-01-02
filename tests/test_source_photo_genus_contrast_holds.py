"""Known held/contextual query rejection before reading any query pixels."""
import contextlib
import io
import unittest
from unittest.mock import patch

from finder_audit import source_photo_genus_contrast as g
from finder_audit import source_photo_catalog_genus_contrast as c
import test_source_photo_genus_contrast as fixture
from test_source_photo_catalog_genus_contrast import fixture as catalog, raw


class GenusHolds(unittest.TestCase):
    setUp = fixture.GenusCLI.setUp
    put = fixture.GenusCLI.put
    row = fixture.GenusCLI.row
    jsonfile = fixture.GenusCLI.jsonfile
    metadata = fixture.GenusCLI.metadata

    def invoke(self, mod, flags):
        if mod is c:
            pin = self.put("catalog.json", raw(catalog()))
            flags += ["--catalog","catalog.json","--catalog-sha256",pin]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = mod.main(flags)
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertTrue(err.getvalue())
        for secret in (str(self.root), self.query, "private-query", "museum.invalid"):
            self.assertNotIn(secret, err.getvalue())

    def test_missing_wrong_and_held_alias_or_known_context(self):
        base = self.flags[:self.flags.index("--registry")]
        for case in ({}, {"held":True}, {"held":True,"alias":True}, {"context":True}):
            metadata = self.metadata(**case)
            invalid = metadata.copy(); invalid[-1] = "f"*64
            cases = [base, base + invalid] if not case else [base + metadata]
            # No decode, weight read, or feature runtime on any failure.
            with patch.object(g.v, "_image", side_effect=AssertionError("query decoded")) as im, \
                    patch.object(g.b, "pinned_inputs", side_effect=AssertionError("weights read")) as weights:
                for mod in (g,c):
                    for flags in cases:
                        self.invoke(mod, flags.copy())
                im.assert_not_called(); weights.assert_not_called()

    def test_held_api_reason_before_query_file_read(self):
        data = self.metadata(held=True)
        kwargs = dict(registry=data[1],registry_pin=data[3],hold_file=data[5],hold_pin=data[7])
        for mod, extra in ((g,()),(c,("absent-catalog.json","a"*64))):
            with patch.object(g.v, "_image", side_effect=AssertionError("query decoded")) as im:
                with self.assertRaisesRegex(g.h.NasoFieldError,"held digital identity"):
                    mod.run(self.root,"absent-query.png",self.query,*extra,
                            "absent-weights.bin","absent-config.json",g.r.USAGE,**kwargs)
                im.assert_not_called()


if __name__ == "__main__":
    unittest.main()
