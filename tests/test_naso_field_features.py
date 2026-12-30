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
from finder_audit import naso_field_features as x, naso_field_fit as f, naso_field_head as h, naso_field_eval as ev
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
        if split=="test":
            self.build_frozen_fixture()
        self.pin_stage()

    def build_frozen_fixture(self):
        """Synthetic head + real evaluator calibration contract; never fit real data."""
        try:
            versions=f._runtime_versions()
        except h.NasoFieldError:
            raise unittest.SkipTest("Optional fit runtime needed for frozen calibration fixture")
        self.args.update(calibration="metadata/validation/calibration.json",
                         fit_review="metadata/train/fit-review.json",
                         fit_receipt="metadata/train/receipt.json",
                         head="metadata/train/head.json",
                         train_features="features/train.json",
                         test_approval_evidence="metadata/test/post-freeze-evidence.txt")
        targets=tuple(sorted(fixtures.TARGETS))
        coeff=np.zeros((len(targets),h.FEATURES))
        for i in range(len(targets)):coeff[i,i]=1
        numeric=dict(mean=[0]*h.FEATURES,scale=[1]*h.FEATURES,coef=coeff.tolist(),
                     intercept=[0]*len(targets))
        by_token={a["asset_id"]:a for a in self.assets}
        def feature_payload(split):
            rows=[]
            for row in self.rows:
                if row["split"]!=split:continue
                label=int(row["aphia_id"]) if row["aphia_id"] else None
                vec=[0]*h.FEATURES
                if row["label_kind"]=="target":vec[targets.index(label)]=10
                item=dict(asset_id=row["asset_id"],split=split,aphia_id=label,
                          image_sha256=by_token[row["asset_id"]]["full_frame_sha256"],feature=vec)
                if split!="train":item.update(view="full_frame",label_kind=row["label_kind"])
                rows.append(item)
            return dict(schema=f.FEATURE_SCHEMA if split=="train" else ev.FEATURE_SCHEMA,
                        backbone=h.BACKBONE,backbone_revision=h.BACKBONE_REVISION,
                        backbone_sha256=h.BACKBONE_SHA256,preprocess=h.PREPROCESS,
                        feature_dimension=h.FEATURES,rows=rows)
        self.write_json(self.args["train_features"],feature_payload("train"))
        digest=lambda path:h._digest((self.root/path).read_bytes())
        fit_review=dict(self.review,schema=f.REVIEW_SCHEMA,features_sha256=digest(self.args["train_features"]),
                        fit_spec=f.FIT_SPEC,runtime_versions=versions)
        self.write_json(self.args["fit_review"],fit_review)
        common={k:self.root/self.args[k] for k in ("plan","rationale","manifest","evidence")}
        with patch.object(f,"_fit",return_value=numeric):
            head,receipt,_=f.build_head(**common,review=self.root/self.args["fit_review"],
                                        review_sha256=digest(self.args["fit_review"]),
                                        features=self.root/self.args["train_features"])
        self.write(self.args["head"],head)
        self.write_json(self.args["fit_receipt"],receipt)
        val_features="features/validation-gate-fixture.json"
        val_approval="metadata/validation/calibration-approval.json"
        val_evidence="metadata/validation/calibration-evidence.txt"
        self.write_json(val_features,feature_payload("validation"))
        self.write(val_evidence,b"Synthetic independent calibration approval fixture only.")
        app=dict(schema=ev.APPROVAL,stage="validation",review_sha256=digest(self.args["fit_review"]),
                 receipt_sha256=digest(self.args["fit_receipt"]),head_sha256=digest(self.args["head"]),
                 feature_sha256=digest(val_features),approval_evidence_sha256=digest(val_evidence),
                 calibration_sha256=None,evaluation_spec=ev.EVAL_SPEC,approval_effective=True,
                 partition_not_previously_inspected_for_selection=True)
        self.write_json(val_approval,app)
        cal=ev.calibrate(**common,review=self.root/self.args["fit_review"],
                         review_sha256=digest(self.args["fit_review"]),
                         train_features=self.root/self.args["train_features"],head=self.root/self.args["head"],
                         receipt=self.root/self.args["fit_receipt"],receipt_sha256=digest(self.args["fit_receipt"]),
                         approval=self.root/val_approval,approval_sha256=digest(val_approval),
                         approval_evidence=self.root/val_evidence,features=self.root/val_features)
        self.assertEqual(cal["status"],"calibration_candidate")
        self.write_json(self.args["calibration"],cal)
        self.write(self.args["test_approval_evidence"],b"Synthetic post-freeze test extraction approval fixture only.")

    def pin_stage(self):
        self.write_json(self.args["index"], self.index)
        self.approval = {"schema": x.TEST_APPROVAL_SCHEMA if self.args["split"]=="test" else x.APPROVAL_SCHEMA, "split": self.args["split"],
                         "source_review_sha256": h._digest((self.root/self.args["source_review"]).read_bytes()),
                         "index_sha256": h._digest((self.root/self.args["index"]).read_bytes()),
                         "evidence_sha256": self.review["evidence_sha256"],
                         "backbone_sha256": h.BACKBONE_SHA256, "preprocess": h.PREPROCESS,
                         "feature_extraction_approved": True}
        if self.args["split"]=="test":
            for name in ("calibration","fit_review","fit_receipt","head","test_approval_evidence"):
                self.approval[name+"_sha256"]=h._digest((self.root/self.args[name]).read_bytes())
            self.approval["partition_not_previously_inspected_for_selection"]=True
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

    def assert_gate_blocked_before_pixels(self):
        reads=[]
        original=x.PrivateTree.read
        def logged(tree,path,maximum):
            reads.append(path)
            return original(tree,path,maximum)
        with patch.object(x.PrivateTree,"read",logged), \
             patch.object(h,"load_backbone_bytes",side_effect=AssertionError("no encoder")):
            with self.assertRaises(h.NasoFieldError):
                x.extract(**self.args)
        self.assertFalse(any(p.startswith(("test/","encoder/","validation/")) for p in reads))
        self.assertFalse((self.root/self.args["output"]).exists())

    def test_test_legacy_approval_and_missing_frozen_gate_block(self):
        self.stage("test")
        old={k:self.approval[k] for k in x.APPROVAL_FIELDS}
        old["schema"]=x.APPROVAL_SCHEMA
        self.write_json(self.args["approval"],old)
        self.args["approval_sha256"]=h._digest((self.root/self.args["approval"]).read_bytes())
        self.assert_gate_blocked_before_pixels()
        self.pin_stage()
        del self.args["calibration"]
        self.assert_gate_blocked_before_pixels()

    def test_test_calibration_tamper_and_blocked_status(self):
        self.stage("test")
        path=self.root/self.args["calibration"]
        original=path.read_bytes()
        self.write(self.args["calibration"],original+b" ")
        self.assert_gate_blocked_before_pixels()
        bad=json.loads(original)
        bad["status"]="calibration_blocked"
        bad["selection"]=None
        self.write_json(self.args["calibration"],bad)
        self.pin_stage() # even re-pinned, blocked calibration is not feasible
        self.assert_gate_blocked_before_pixels()

    def test_test_calibration_review_binding_and_counts(self):
        self.stage("test")
        bad=json.loads((self.root/self.args["calibration"]).read_bytes())
        bad["selection"]["counts"][str(sorted(fixtures.TARGETS)[0])]["total"]+=1
        self.write_json(self.args["calibration"],bad)
        self.pin_stage()
        self.assert_gate_blocked_before_pixels()
        self.stage("test")
        review=json.loads((self.root/self.args["fit_review"]).read_bytes())
        review["assets"][0]["full_frame_sha256"]="0"*64
        self.write_json(self.args["fit_review"],review);self.pin_stage()
        self.assert_gate_blocked_before_pixels()

    def test_train_and_validation_do_not_accept_test_gate_inputs(self):
        for split in ("train","validation"):
            self.stage(split)
            self.args["calibration"]="metadata/validation/no-file.json"
            self.assert_gate_blocked_before_pixels()

    def test_test_separate_approval_evidence_and_path_roles(self):
        self.stage("test")
        self.write(self.args["test_approval_evidence"],(self.root/self.args["evidence"]).read_bytes())
        self.pin_stage()
        self.assert_gate_blocked_before_pixels()
        self.stage("test")
        self.args["calibration"]="test/misplaced.png"
        self.assert_gate_blocked_before_pixels()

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
