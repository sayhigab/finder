"""Synthetic-only tests for the private human review transport package."""
import hashlib
import io
import json
import os
import shutil
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, PngImagePlugin
from tools.naso_blind_review import generate, ReviewError, FIELDS, blind_png


@unittest.skipUnless(os.name == "posix", "requires POSIX owner-only modes")
class BlindReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.images = self.root / "private_images"
        self.images.mkdir(mode=0o700)
        self.index = self.root / "private_index.jsonl"
        self.output = self.root / "private_review"
        self.ids = ["0123456789abcdef", "abcdef0123456789"]
        self.rows = []
        for i, image_id in enumerate(self.ids):
            image = Image.new("RGB", (8, 5), (i + 10, 20, 30))
            metadata = PngImagePlugin.PngInfo()
            metadata.add_text("PRIVATE_SOURCE", "PRIVATE_LABEL_SENTINEL")
            payload = io.BytesIO()
            image.save(payload, format="PNG", pnginfo=metadata)
            data = payload.getvalue()
            (self.images / (image_id + ".png")).write_bytes(data)
            self.rows.append({"id": image_id, "sha256": hashlib.sha256(data).hexdigest()})
        self.write_index()

    def tearDown(self):
        self.temp.cleanup()

    def write_index(self):
        self.index.write_text("".join(json.dumps(row) + "\n" for row in self.rows),
                              encoding="utf-8")

    def test_cli_package_draft_and_stripped_image(self):
        # Entrypoint is intentionally not a public CLI subcommand.
        result = subprocess.run(
            [sys.executable, "tools/naso_blind_review.py", "--index", str(self.index),
             "--images", str(self.images), "--output", str(self.output)],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(x.name for x in self.output.iterdir()),
                         {"index.html", "review-draft.jsonl", "images"})
        self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o700)
        self.assertEqual(stat.S_IMODE((self.output / "images").stat().st_mode), 0o700)
        for path in self.output.rglob("*"):
            self.assertFalse(path.is_symlink())
            if path.is_file():
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
                self.assertEqual(path.stat().st_nlink, 1)
                self.assertNotIn(b"PRIVATE_LABEL_SENTINEL", path.read_bytes())
                self.assertNotIn(str(self.images).encode(), path.read_bytes())
        for image_id in self.ids:
            src = self.images / (image_id + ".png")
            dst = self.output / "images" / (image_id + ".png")
            self.assertNotEqual(src.stat().st_ino, dst.stat().st_ino)
            self.assertIn(b"PRIVATE_LABEL_SENTINEL", src.read_bytes())
            with Image.open(src) as before, Image.open(dst) as after:
                self.assertEqual(before.tobytes(), after.tobytes())
                self.assertEqual(after.format, "PNG")
        rows = [json.loads(line) for line in (self.output / "review-draft.jsonl").read_text().splitlines()]
        self.assertEqual([row["id"] for row in rows], self.ids)
        for row in rows:
            self.assertEqual(row["review_status"], "draft")
            self.assertTrue(all(row[key] == "" for key, _ in FIELDS))
            self.assertFalse(set(row) & {"sha256", "label", "eligible", "train", "observer", "source_url"})
            self.assertEqual(row["best_support"], "")
            self.assertEqual(row["any_fish_in_frame"], "")
            self.assertEqual(row["any_naso_in_frame"], "")
        html = (self.output / "index.html").read_text()
        self.assertIn("connect-src 'none'", html)
        self.assertIn("form-action 'none'", html)
        self.assertIn("Download private draft", html)
        self.assertNotIn("localStorage", html)
        self.assertNotIn("fetch(", html)
        for row in self.rows:
            self.assertNotIn(row["sha256"], html)

    @unittest.skipUnless(shutil.which("node"), "optional local JavaScript runtime")
    def test_inline_navigation_and_draft_download_logic(self):
        generate(self.index, self.images, self.output)
        html = (self.output / "index.html").read_text()
        script = html.split("<script>", 1)[1].split("</script>", 1)[0]
        # Minimal DOM stand-in tests state transitions and draft serialization,
        # not browser rendering, CSP enforcement, or real download permissions.
        harness = r"""
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const nodes = new Map();
class El {
  constructor(tag) { this.tag = tag; this.children = []; this.handlers = {}; this.value = ""; }
  set id(id) { nodes.set(id,this); }
  append(...children) { this.children.push(...children); }
  replaceChildren() { this.children = []; }
  addEventListener(type,fn) { this.handlers[type] = fn; }
  click() { if(this.handlers.click) this.handlers.click(); }
}
const document = {
  getElementById: id => {if(!nodes.has(id)) nodes.set(id,new El("base")); return nodes.get(id);},
  createElement: tag => new El(tag)
};
let downloaded, confirmed = false;
const window = {confirm: () => confirmed};
const URL = {createObjectURL: blob => {downloaded = blob; return "blob:synthetic";},revokeObjectURL: () => {}};
vm.runInNewContext(fs.readFileSync(0,"utf8"),{document,window,URL,Blob,setTimeout:fn=>fn()});
let get = id => document.getElementById(id);
assert.equal(get("imageid").textContent,"0123456789abcdef");
assert.equal(get("photo").src,"images/0123456789abcdef.png");
get("field-whole_lateral").value="O"; get("field-whole_lateral").handlers.input();
get("field-note").value="Synthetic note"; get("field-note").handlers.input();
get("next").click();
assert.equal(get("imageid").textContent,"abcdef0123456789");
get("field-head_profile").value="I";get("field-head_profile").handlers.input();
get("prev").click();
assert.equal(get("field-whole_lateral").value,"O");
assert.equal(get("field-note").value,"Synthetic note");
get("download").click();assert.equal(downloaded,undefined);
confirmed=true;get("download").click();
(async()=> {
  const rows=(await downloaded.text()).trim().split("\n").map(JSON.parse);
  assert.equal(rows.length,2);
  assert.equal(rows[0].whole_lateral,"O"); assert.equal(rows[1].head_profile,"I");
  assert.equal(rows[0].review_status,"draft"); assert.equal(rows[1].review_status,"draft");
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
        result = subprocess.run(["node", "-e", harness], input=script, text=True,
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_wrong_digest_rolls_back(self):
        self.rows[1]["sha256"] = "b" * 64
        self.write_index()
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())

    def test_extra_fields_and_duplicate_ids_rejected(self):
        self.rows[0]["label"] = "PRIVATE_LABEL_SENTINEL"
        self.write_index()
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())
        del self.rows[0]["label"]
        self.rows[1]["id"] = self.rows[0]["id"]
        self.write_index()
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())

    def test_unsafe_id_and_duplicate_index_key_rejected(self):
        self.rows[1]["id"] = "../private.png"
        self.write_index()
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.index.write_text('{"id":"0123456789abcdef","id":"abcdef0123456789","sha256":"' +
                              self.rows[0]["sha256"] + '"}\n')
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())

    def test_symlink_and_hardlink_rejected(self):
        path = self.images / (self.ids[0] + ".png")
        other = self.root / "another.png"
        path.rename(other)
        path.symlink_to(other)
        with self.assertRaises(OSError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())
        path.unlink()
        os.link(other, path)
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.assertFalse(self.output.exists())

    def test_output_git_tree_and_existing_directory_rejected(self):
        self.output.mkdir()
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, self.output)
        self.output.rmdir()
        tree = self.root / "tree"
        tree.mkdir()
        (tree / ".git").write_text("gitdir: somewhere")
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, tree / "private")
        self.assertFalse((tree / "private").exists())

    def test_shared_output_parent_rejected(self):
        public = self.root / "public"
        public.mkdir(mode=0o755)
        public.chmod(0o755)
        with self.assertRaises(ReviewError):
            generate(self.index, self.images, public / "review")
        self.assertFalse((public / "review").exists())

    def test_unindexed_file_never_copied(self):
        (self.images / "PRIVATE_UNINDEXED.jpg").write_bytes(b"sentinel")
        generate(self.index, self.images, self.output)
        self.assertEqual(set(p.name for p in (self.output / "images").iterdir()),
                         {image_id + ".png" for image_id in self.ids})

    def test_non_png_and_trailing_payload_rejected(self):
        with self.assertRaises(ReviewError):
            blind_png(b"not an image")
        data = (self.images / (self.ids[0] + ".png")).read_bytes()
        with self.assertRaises(ReviewError):
            blind_png(data + b"PRIVATE_LABEL_SENTINEL")


if __name__ == "__main__":
    unittest.main()
