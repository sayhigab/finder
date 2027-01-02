"""Every legacy public comparator must use the pinned current rights gate."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch

from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_bioclip as b
from finder_audit import source_photo_parts as p
from finder_audit import source_photo_palette as palette
from finder_audit import source_photo_bioclip_trait as trait
import test_source_photo_parts as fixture
import test_source_photo_retrieval as retrieval_fixture


class ComparatorHoldsTest(unittest.TestCase):
    setUp = fixture.PartsTest.setUp
    put = fixture.PartsTest.put
    jsonfile = fixture.PartsTest.jsonfile
    row = fixture.PartsTest.row
    box = fixture.PartsTest.box
    setup_case = fixture.PartsTest.setup_case
    review = fixture.PartsTest.review

    def cases(self, rows, boxed, held, token):
        flags, _ = fixture.PartsTest.setup_regions(
            self, rows, [self.review(row) for row in boxed], [self.box(row) for row in boxed])
        flags = flags[:flags.index("--backbone")]
        base = flags[:flags.index("--regions")]
        hold = retrieval_fixture.with_holds(self, base, held)
        hold = hold[-4:]
        bio = ["--bioclip-weights", "absent-bio.bin", "--bioclip-config", "absent-bio-config.json"]
        dino = ["--backbone", "absent-dino.safetensors", "--backbone-config", "absent-dino.json"]
        use = ["--usage", s.r.USAGE]
        return [
            (s, base + hold), (b, base + hold + bio + use),
            (p, flags + hold + dino + use), (palette, flags + hold + use),
            (trait, flags + hold + bio + use + ["--record-id", token]),
        ]

    def invoke(self, mod, flags):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                status = mod.main(flags)
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, 2, err.getvalue())
        self.assertEqual(out.getvalue(), "")
        for secret in ("private1", "museum.invalid", "Private Credit", "photo1.png"):
            self.assertNotIn(secret, err.getvalue())

    def test_all_require_pinned_hold_before_audit(self):
        row = self.row(1)
        for mod, flags in self.cases([row], [row], [], row["record_id"]):
            with self.subTest(module=mod.__name__), patch.object(s.r, "summarize",
                    side_effect=AssertionError("image audit before valid hold")) as audit:
                offset = flags.index("--holds")
                self.invoke(mod, flags[:offset] + flags[offset+4:])
                bad = flags.copy()
                bad[bad.index("--holds-sha256")+1] = "f"*64
                self.invoke(mod, bad)
                audit.assert_not_called()

    def test_stale_gallery_held_direct_and_alias_never_decoded(self):
        for alias in (False, True):
            row = self.row(1)
            rows = [row]
            held = row
            if alias:
                held = self.row(2)
                row["duplicate_group"] = held["duplicate_group"] = "a"*64
                rows.append(held)
            cases = self.cases(rows, [row], [held], row["record_id"])
            inspect = s.r.image_info
            def guard(raw):
                if s.h._digest(raw) in {row["sha256"], held["sha256"]}:
                    raise AssertionError("held digital identity inspected")
                return inspect(raw)
            for mod, flags in cases:
                with self.subTest(alias=alias, module=mod.__name__), \
                        patch.object(s.r, "image_info", side_effect=guard) as info, \
                        patch.object(p, "read_focal", side_effect=AssertionError("stale gallery crop")) as focal, \
                        patch.object(s.d, "descriptors", side_effect=AssertionError("stale descriptor")) as desc, \
                        patch.object(b, "runtime", side_effect=AssertionError("stale model")) as model:
                    self.invoke(mod, flags)
                    info.assert_not_called(); focal.assert_not_called()
                    desc.assert_not_called(); model.assert_not_called()

    def test_unrelated_held_identity_allows_filtered_retrieval_and_palette(self):
        row, held = self.row(1), self.row(2, "tractus")
        cases = self.cases([row, held], [row], [held], row["record_id"])
        inspect = s.r.image_info
        def guard(raw):
            if s.h._digest(raw) == held["sha256"]:
                raise AssertionError("unrelated held original inspected")
            return inspect(raw)
        for mod, flags in cases:
            if mod not in (s, palette):
                continue
            out, err = io.StringIO(), io.StringIO()
            with patch.object(s.r, "image_info", side_effect=guard), \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(mod.main(flags), 0, err.getvalue())
            receipt = json.loads(out.getvalue())
            self.assertEqual(receipt["rights_hold_manifest_sha256"], flags[flags.index("--holds-sha256")+1])
            self.assertFalse(receipt["scientific_validation"])
            self.assertFalse(receipt["training_performed"])
            self.assertEqual(receipt.get("target_assets", receipt.get("common_target_assets")), 1)
            self.assertEqual(receipt.get("control_assets", receipt.get("common_control_assets")), 0)


if __name__ == "__main__":
    unittest.main()
