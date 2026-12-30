"""Synthetic engineering tests only, no scientific images or model weights."""
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image
from finder_audit import naso_field_features as x, naso_field_fit as f, naso_field_head as h
import test_naso_field_manifest as fixtures


def png(i, view):
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), ((i // 256) % 256, i % 256, view)).save(buffer, format="PNG")
    return buffer.getvalue()


class FeatureTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.NasoFieldManifestTests()
        self.fixture.setUp()
        self.root = self.fixture.root
        self.addCleanup(self.fixture.tearDown)
        for directory in ("metadata", "encoder", "features", "metadata/train", "metadata/validation",
                          "metadata/test"):
            (self.root / directory).mkdir(mode=0o700)
        self.rows = fixtures.supported_rows()
        self.assets = []
        self.data = {}
        for i, row in enumerate(self.rows, 1):
            token = row["asset_id"]
            row["full_frame_review"] = "verified"
            paired = row["split"] == "test" and row["label_kind"] != "nonfish"
            if paired:
                row.update(fish_only_review="verified", background_only_review="verified")
            views = x.VIEWS if paired else ("full_frame",)
            self.data[token] = {"original": png(i, 0), **{v: png(i, j+1) for j, v in enumerate(views)}}
            self.assets.append({"asset_id": token, "primary_for_capture": True,
                **{v + "_sha256": h._digest(self.data[token][v]) if v in self.data[token] else None
                   for v in ("original", *x.VIEWS)}})
        self.fixture.audit(self.rows)
        self.write("metadata/plan.json", self.fixture.plan.read_bytes())
        self.write("metadata/rationale.json", self.fixture.rationale.read_bytes())
        self.write("metadata/manifest.csv", self.fixture.manifest.read_bytes())
        self.write("metadata/evidence.txt", b"Synthetic mock external evidence only.")
        self.write("encoder/config.json", b"Synthetic placeholder")
        self.write("encoder/weights.safetensors", b"Synthetic placeholder")
        self.review = {"schema": x.SOURCE_REVIEW_SCHEMA, "assets": self.assets,
                       **{flag: True for flag in f.REVIEW_FLAGS}}
        for name, file in (("plan", "plan.json"), ("rationale", "rationale.json"),
                           ("manifest", "manifest.csv"), ("evidence", "evidence.txt")):
            self.review[name + "_sha256"] = h._digest((self.root/"metadata"/file).read_bytes())
        self.pin_review()

    def write(self, relative, data):
        path = self.root / relative
        if not path.parent.exists():
            path.parent.mkdir(parents=True, mode=0o700)
        path.write_bytes(data)
        path.chmod(0o600)

    def write_json(self, relative, obj):
        self.write(relative, h._canonical(obj).encode())

    def pin_review(self):
        self.write_json("metadata/review.json", self.review)

    def stage(self, split):
        (self.root / split).mkdir(mode=0o700, exist_ok=True)
        records = []
        for row in self.rows:
            if row["split"] != split:
                continue
            token = row["asset_id"]
            record = {"asset_id": token}
            for view in ("original", *x.VIEWS):
                if view in self.data[token]:
                    filename = f"{split}/{token}-{view}.png"
                    self.write(filename, self.data[token][view])
                    record[view] = filename
                else:
                    record[view] = None
            records.append(record)
        self.index = {"schema": x.INDEX_SCHEMA, "split": split, "assets": records}
        self.args = dict(private_root=str(self.root), split=split, output=f"features/{split}.json",
                         plan="metadata/plan.json", rationale="metadata/rationale.json",
                         manifest="metadata/manifest.csv", source_review="metadata/review.json",
                         evidence="metadata/evidence.txt", approval=f"metadata/{split}/approval.json",
                         index=f"metadata/{split}/index.json", backbone="encoder/weights.safetensors",
                         backbone_config="encoder/config.json")
        self.pin_stage()

    def pin_stage(self):
        self.write_json(self.args["index"], self.index)
        self.approval = {"schema": x.APPROVAL_SCHEMA, "split": self.args["split"],
                         "source_review_sha256": h._digest((self.root/self.args["source_review"]).read_bytes()),
                         "index_sha256": h._digest((self.root/self.args["index"]).read_bytes()),
                         "evidence_sha256": self.review["evidence_sha256"],
                         "backbone_sha256": h.BACKBONE_SHA256, "preprocess": h.PREPROCESS,
                         "feature_extraction_approved": True}
        self.write_json(self.args["approval"], self.approval)
        self.args.update(source_review_sha256=self.approval["source_review_sha256"],
                         approval_sha256=h._digest((self.root/self.args["approval"]).read_bytes()))

    def run_mocked(self):
        with patch.object(h,"load_backbone_bytes",return_value=object()) as load, \
             patch.object(h,"encode_image_bytes",return_value=np.arange(h.FEATURES,dtype=np.float32)) as encode, \
             patch.dict(sys.modules,{"torch":SimpleNamespace(set_num_threads=lambda n:None)}):
            summary = x.extract(**self.args)
        self.assertEqual(load.call_count,1)
        self.assertEqual(encode.call_count,summary["feature_rows"])
        self.assertFalse(summary["scientific_validation"])
        self.assertFalse(summary["training_authorized_by_interface"])
        self.assertNotIn("PRIVATE_",json.dumps(summary))
        output = self.root / self.args["output"]
        self.assertEqual(output.stat().st_mode & 0o777,0o600)
        self.assertEqual(summary["features_sha256"],h._digest(output.read_bytes()))
        return json.loads(output.read_text())

    def test_train_only_compatible_with_fitter(self):
        self.stage("train")
        self.assertFalse((self.root/"test").exists())
        self.assertFalse((self.root/"validation").exists())
        p = self.run_mocked()
        self.assertEqual(p["schema"], f.FEATURE_SCHEMA)
        rows=f._read_rows((self.root/"metadata/manifest.csv").read_bytes())
        primary=f._review_rows(self.review,rows)
        X,y=f._feature_rows(p,primary)
        self.assertEqual(X.shape,(120,h.FEATURES))
        self.assertEqual(set(y),set(fixtures.TARGETS))
        self.assertEqual({r["split"] for r in p["rows"]},{"train"})
        self.assertTrue(all(set(r)=={"asset_id","split","aphia_id","image_sha256","feature"} for r in p["rows"]))

    def test_validation_and_test_exact_schema(self):
        for split in ("validation","test"):
            self.stage(split)
            p=self.run_mocked()
            self.assertEqual(p["schema"],x.HELDOUT_SCHEMA)
            for r in p["rows"]:
                self.assertEqual(set(r),{"asset_id","split","view","label_kind","aphia_id","image_sha256","feature"})
                self.assertEqual(r["split"],split)
                if split=="validation" or r["label_kind"]=="nonfish":
                    self.assertEqual(r["view"],"full_frame")
                if r["label_kind"]=="nonfish":
                    self.assertIsNone(r["aphia_id"])
                review=next(a for a in self.assets if a["asset_id"]==r["asset_id"])
                self.assertEqual(r["image_sha256"],review[r["view"]+"_sha256"])
            expected=100 if split=="validation" else 340
            self.assertEqual(len(p["rows"]),expected)

    def blocked(self, before_model=True):
        with patch.object(h,"load_backbone_bytes",return_value=object()) as model, \
             patch.object(h,"encode_image_bytes",return_value=np.zeros(h.FEATURES)), \
             patch.dict(sys.modules,{"torch":SimpleNamespace(set_num_threads=lambda n:None)}):
            with self.assertRaises(h.NasoFieldError):
                x.extract(**self.args)
        if before_model:
            model.assert_not_called()
        self.assertFalse((self.root/self.args["output"]).exists())

    def test_review_and_approval_pins(self):
        self.stage("train")
        self.args["approval_sha256"]="0"*64
        self.blocked()
        self.pin_stage()
        self.review[f.REVIEW_FLAGS[0]]=False
        self.pin_review();self.pin_stage();self.blocked()

    def test_stage_index_and_heldout_exclusion(self):
        self.stage("train")
        self.index["assets"][0]["original"]="test/heldout.png"
        self.pin_stage();self.blocked()
        self.stage_index_restore()
        self.index["assets"][0]["asset_id"]=next(r["asset_id"] for r in self.rows if r["split"]=="test")
        self.pin_stage();self.blocked()

    def stage_index_restore(self):
        self.stage("train")

    def test_modified_image_and_original_blocked(self):
        self.stage("train")
        path=self.index["assets"][0]["original"]
        self.write(path,b"changed")
        self.blocked(before_model=False)

    def test_escape_symlink_and_permissions(self):
        self.stage("train")
        self.args["plan"]="test/fake.png"
        self.blocked()
        self.args["plan"]="metadata/plan.json"
        p=self.root/self.args["plan"]
        p.rename(p.with_name("real.json"));p.symlink_to("real.json")
        self.blocked()
        p.unlink();p.with_name("real.json").rename(p);p.chmod(0o644)
        self.blocked()

    def test_git_ancestor_and_path_root(self):
        self.stage("train")
        (self.root/".git").write_text("worktree pointer")
        self.blocked()

    def test_bare_git_root_rejected(self):
        self.stage("train")
        (self.root/"HEAD").write_text("ref: refs/heads/synthetic")
        (self.root/"objects").mkdir(mode=0o700)
        (self.root/"refs").mkdir(mode=0o700)
        self.blocked()

    def test_preexisting_destination_blocks_before_private_reads(self):
        self.stage("test")
        self.write(self.args["output"],b"synthetic prior output")
        with patch.object(x.PrivateTree,"read",side_effect=AssertionError("must not read")), \
             patch.object(h,"load_backbone_bytes",side_effect=AssertionError("must not load")):
            with self.assertRaises(h.NasoFieldError):
                x.extract(**self.args)
        self.assertEqual((self.root/self.args["output"]).read_bytes(),b"synthetic prior output")

    def test_nonfinite_mock_vector_no_output(self):
        self.stage("train")
        with patch.object(h,"load_backbone_bytes",return_value=object()), \
             patch.object(h,"encode_image_bytes",return_value=np.full(h.FEATURES,np.nan)), \
             patch.dict(sys.modules,{"torch":SimpleNamespace(set_num_threads=lambda n:None)}):
            with self.assertRaises(h.NasoFieldError):
                x.extract(**self.args)
        self.assertFalse((self.root/self.args["output"]).exists())

    def test_private_image_byte_equivalence_and_hardlink(self):
        self.stage("train")
        record=self.index["assets"][0]
        full=self.root/record["full_frame"]
        np.testing.assert_array_equal(h.preprocess_image(full),
                                      h.preprocess_image_bytes(full.read_bytes()))
        other=self.root/"train/other-link.png"
        os.link(full,other)
        self.blocked(before_model=False)

    def test_wrong_output_split_and_stage_approval(self):
        self.stage("train")
        self.args["output"]="features/test.json"
        self.blocked()
        self.args["output"]="features/train.json"
        self.approval["split"]="test"
        self.write_json(self.args["approval"],self.approval)
        self.args["approval_sha256"]=h._digest((self.root/self.args["approval"]).read_bytes())
        self.blocked()

    def test_atomic_no_overwrite(self):
        self.stage("train")
        with x.PrivateTree(str(self.root)) as tree:
            tree.atomic_new("features/train.json",b"first")
            with self.assertRaises(h.NasoFieldError):
                tree.atomic_new("features/train.json",b"second")
        self.assertEqual((self.root/"features/train.json").read_bytes(),b"first")
        self.assertEqual([p.name for p in (self.root/"features").iterdir()],["train.json"])

    def test_cli_bad_pin_is_private_and_no_output(self):
        self.stage("train")
        args=[sys.executable,"-m","finder_audit.naso_field_features","train"]
        for name,value in self.args.items():
            if name!="split":
                args.extend(["--"+name.replace("_","-"),str(value) if name!="approval_sha256" else "0"*64])
        proc=subprocess.run(args,capture_output=True,text=True)
        self.assertEqual(proc.returncode,2,proc.stderr)
        self.assertNotIn(str(self.root),proc.stdout+proc.stderr)
        self.assertFalse((self.root/self.args["output"]).exists())


if __name__=="__main__":
    unittest.main()
