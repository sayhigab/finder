import hashlib
import json
from io import BytesIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    import swg_materialize as swg
finally:
    sys.path.pop(0)


def jpeg(color="red", size=(100, 80)):
    out = BytesIO()
    Image.new("RGB", size, color).save(out, format="JPEG")
    return out.getvalue()


def row(role="train", group="private_site"):
    return {"role": role, "group": group, "width": 100, "height": 80,
            "label": "ferret_badger", "bbox": [1.2, 3.4, 40.5, 40.7],
            "file_name": "public/lao/private_site.jpg"}


class SWGMaterializeTests(unittest.TestCase):
    def test_unmodified_source_and_rounded_box(self):
        raw = jpeg()
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            result = swg.materialize_one(1, row(), output, fetch=lambda _: raw)
            self.assertEqual(result["bbox"], (1, 3, 42, 45))
            self.assertEqual(result["raw_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertEqual((output / "images/0001.jpg").read_bytes(), raw)
            self.assertNotIn("private_site", result["image"])

    def test_dimension_mismatch_and_corrupt_file_fail(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            for raw, code in [(jpeg(size=(20, 20)), "dimensions_differ"),
                              (b"corrupt", "download_or_decode_failure")]:
                result = swg.materialize_one(1, row(), output, fetch=lambda _: raw)
                self.assertEqual(result, {"ordinal": 1, "failure": code})
            self.assertEqual(list((output / "images").iterdir()), [])

    def test_duplicates_in_same_split_fail_as_well(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            a = swg.materialize_one(1, row(), output, fetch=lambda _: jpeg())
            b = swg.materialize_one(2, row(), output, fetch=lambda _: jpeg())
            with patch.object(swg, "EXPECTED", {"train": 2}):
                result = swg.summarize([a, b])
            self.assertFalse(result["complete_support"])
            self.assertEqual(result["exact_duplicate_groups"], 1)
            self.assertEqual(result["exact_duplicate_images"], 2)

    def test_aliased_manifest_does_not_contain_source_identifiers(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            a = swg.materialize_one(1, row(), output, fetch=lambda _: jpeg())
            b = swg.materialize_one(2, row("heldout_test", "private_other"),
                                    output, fetch=lambda _: jpeg("blue"))
            with patch.object(swg, "EXPECTED", {"train": 1, "heldout_test": 1}):
                self.assertTrue(swg.summarize([a, b])["complete_support"])
            digest = swg.write_manifest(output, [a, b])
            manifest = (output / "manifest.csv").read_bytes()
            self.assertEqual(digest, hashlib.sha256(manifest).hexdigest())
            self.assertNotIn(b"private_", manifest)
            self.assertIn(b"known-01,event-0001", manifest)
            self.assertIn(b"holdout-01,event-0002", manifest)

    def test_archive_digest_verified_before_any_download(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.zip"
            bad.write_bytes(b"not the pinned metadata")
            with self.assertRaisesRegex(ValueError, "archive differs"):
                swg.validate_selection(bad, Path(d) / "missing.json")

    def test_verify_detects_tampering_before_inference(self):
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            a = swg.materialize_one(1, row(), output, fetch=lambda _: jpeg())
            b = swg.materialize_one(2, row("heldout_test", "private_other"),
                                    output, fetch=lambda _: jpeg("blue"))
            items = [a, b]
            cohort = swg.selection_digest([x["record"] for x in items])
            with patch.object(swg, "COHORT_SHA256", cohort), patch.object(
                    swg, "EXPECTED", {"train": 1, "heldout_test": 1}):
                preflight = swg.summarize(items)
                credits = json.dumps({"items": items}).encode()
                (output / "private_credits.json").write_bytes(credits)
                preflight["credits_sha256"] = hashlib.sha256(credits).hexdigest()
                preflight["manifest_sha256"] = swg.write_manifest(output, items)
                (output / "preflight.json").write_text(json.dumps(preflight))
                self.assertTrue(swg.verify_materialized(output)["complete_support"])
                manifest = output / "manifest.csv"
                original = manifest.read_bytes()
                manifest.write_bytes(original + b" ")
                with self.assertRaisesRegex(ValueError, "Manifest integrity"):
                    swg.verify_materialized(output)
                manifest.write_bytes(original)
                (output / a["image"]).write_bytes(jpeg("green"))
                with self.assertRaisesRegex(ValueError, "Source image integrity"):
                    swg.verify_materialized(output)

    def test_mpo_primary_frame_with_smaller_auxiliary_only(self):
        def mpo(auxiliary_size):
            out = BytesIO()
            Image.new("RGB", (100, 80), "red").save(
                out, format="MPO", save_all=True,
                append_images=[Image.new("RGB", auxiliary_size, "blue")])
            return out.getvalue()
        raw = mpo((20, 10))
        with tempfile.TemporaryDirectory() as d:
            output = Path(d)
            (output / "images").mkdir()
            result = swg.materialize_one(1, row(), output, fetch=lambda _: raw)
            self.assertEqual(result["source_format"], "MPO")
            self.assertEqual((output / result["image"]).read_bytes(), raw)
            with Image.open(output / result["image"]) as im:
                self.assertEqual(im.tell(), 0)
                decoded = im.convert("RGB")
                self.assertEqual(hashlib.sha256(str(decoded.size).encode()
                                               + decoded.tobytes()).hexdigest(),
                                 result["decoded_sha256"])
            ambiguous = swg.materialize_one(2, row(), output,
                                            fetch=lambda _: mpo((100, 80)))
            self.assertEqual(ambiguous["failure"], "ambiguous_mpo")
