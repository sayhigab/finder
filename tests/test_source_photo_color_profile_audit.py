"""Synthetic-only verification of color-profile audit and held-asset exclusion."""
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

from PIL import Image, ImageCms

from experiments import source_photo_color_profile_audit as a
import test_source_photo_retrieval as fixture


def png(image, profile=None):
    b = io.BytesIO()
    image.save(b, "PNG", **({} if profile is None else {"icc_profile": profile}))
    return b.getvalue()


class ColorProfileTest(unittest.TestCase):
    def test_strict_rgb_tagged_and_untagged(self):
        image = Image.new("RGB", (9, 7), (112, 93, 226))
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        state, base, managed = a.decode_views(png(image, profile))
        self.assertEqual(state, "managed")
        self.assertEqual(base.size, managed.size)
        mean, maximum, changed = a.pixel_difference(base, managed)
        self.assertEqual((mean, maximum, changed), (0., 0, 0.))
        self.assertEqual(a.decode_views(png(image))[0], "untagged")
        self.assertEqual(a.decode_views(png(Image.new("RGBA", (9, 7))))[0],
                         "strict_decode_failed")

    def test_invalid_or_incompatible_embedded_profile_not_inferred(self):
        image = Image.new("RGB", (9, 7))
        lab = ImageCms.ImageCmsProfile(ImageCms.createProfile("LAB")).tobytes()
        for bad in (b"not a profile", lab):
            state, base, managed = a.decode_views(png(image, bad))
            self.assertEqual(state, "invalid_or_unsupported_icc")
            self.assertIsNotNone(base)
            self.assertIsNone(managed)
        # PNG decoder may reject oversized compressed ICC before the audit
        # sees the tag; either safe rejection is correct, never convert.
        state, _, managed = a.decode_views(png(image, b"x"*(a.MAX_ICC_BYTES+1)))
        self.assertIn(state, ("strict_decode_failed", "invalid_or_unsupported_icc"))
        self.assertIsNone(managed)

    def test_tiled_channel_and_pixel_counts(self):
        image = Image.new("RGB", (2, a.TILE_ROWS+1), (1, 2, 3))
        changed = image.copy()
        changed.putpixel((1, a.TILE_ROWS), (11, 22, 33))
        mean, maximum, pixels = a.pixel_difference(image, changed)
        self.assertAlmostEqual(mean, 60 / (3*image.width*image.height))
        self.assertEqual(maximum, 30)
        self.assertAlmostEqual(pixels, 1 / (image.width*image.height))
        with self.assertRaises(a.h.NasoFieldError):
            a.pixel_difference(image, Image.new("RGB", (2, 3)))


class CLIColorProfileTest(unittest.TestCase):
    setUp = fixture.RetrievalTest.setUp
    put = fixture.RetrievalTest.put
    jsonfile = fixture.RetrievalTest.jsonfile
    row = fixture.RetrievalTest.row
    box = fixture.RetrievalTest.box
    setup_case = fixture.RetrievalTest.setup_case

    def hold_entry(self, row):
        return {"record_id": row["record_id"], "original_sha256": row["sha256"],
                "reason": "conflicting_license",
                "evidence_urls": ["https://fixture.invalid/source"], "note": "synthetic"}

    def flags(self, rows, boxed, held):
        flags, _, _ = self.setup_case(rows, [self.box(x) for x in boxed])
        hold = {"schema": a.rights.SCHEMA, "usage": a.r.USAGE,
                "registry_sha256": flags[flags.index("--registry-sha256")+1],
                "holds": [self.hold_entry(row) for row in held]}
        pin = self.jsonfile("holds.json", hold)
        return flags + ["--holds", "holds.json", "--holds-sha256", pin,
                        "--usage", a.r.USAGE]

    def cli(self, flags, good=True):
        command = Path(__file__).resolve().parents[1] / "experiments" / "source_photo_color_profile_audit.py"
        result = subprocess.run([sys.executable, str(command), *flags], text=True, capture_output=True)
        self.assertEqual(result.returncode, 0 if good else 2, result.stderr)
        for private in ("private1", "photo1.png", "Private Credit", "fixture.invalid"):
            self.assertNotIn(private, result.stdout + result.stderr)
        return json.loads(result.stdout) if good else result.stderr

    def test_hold_alias_never_opens_pixels(self):
        held = self.row(1)
        alias = copy.deepcopy(held)
        alias.update(record_id="private2", file="photo2.png")
        self.put(alias["file"], (self.root / held["file"]).read_bytes())
        b, c = self.row(3), self.row(4, "chirurgus")
        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        data = png(Image.new("RGB", (400, 250), (11, 22, 33)), profile)
        b.update(sha256=self.put(b["file"], data), bytes=len(data))
        flags = self.flags([held, alias, b, c], [b, c], [alias])
        # Both held and non-held alias become unavailable after pinning.
        # Any attempt to open them would now fail the entire run.
        (self.root / held["file"]).unlink()
        (self.root / alias["file"]).unlink()
        result = self.cli(flags)
        self.assertEqual(result["explicit_holds"], 1)
        self.assertEqual(result["held_digital_component_records_excluded"], 2)
        for scope in result["scopes"].values():
            self.assertEqual(scope["assets"], 2)
            self.assertEqual(scope["states"], {"managed": 1, "untagged": 1})
            self.assertEqual(scope["changed_managed_assets"], 0)
        for field in ("originals_modified", "biological_colour_confirmation", "ambient_light_corrected",
                      "untagged_profile_assumed", "frozen_preprocessing_changed", "model_eligible",
                      "training_performed", "scientific_validation", "independence_certified"):
            self.assertFalse(result[field])

    def test_pins_and_original_tamper_fail_closed(self):
        row = self.row(1)
        flags = self.flags([row], [row], [])
        for option in ("--registry-sha256", "--boxes-sha256", "--holds-sha256"):
            bad = flags.copy()
            bad[bad.index(option)+1] = "a"*64
            self.cli(bad, False)
        self.put(row["file"], b"tampered")
        self.cli(flags, False)


if __name__ == "__main__":
    unittest.main()
