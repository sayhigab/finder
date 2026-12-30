"""Synthetic engineering fixtures only: no scientific data or performance."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from finder_audit import naso_field_fit as f, naso_field_head as h
import test_naso_field_manifest as fixtures

def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()

class FitTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixtures.NasoFieldManifestTests()
        self.fixture.setUp()
        self.root = self.fixture.root
        self.addCleanup(self.fixture.tearDown)
        self.review = self.root / "PRIVATE_REVIEW.json"
        self.evidence = self.root / "PRIVATE_EVIDENCE.txt"
        self.features = self.root / "PRIVATE_FEATURES.json"
        self.evidence.write_text("Synthetic fixture only; not real review.")
        self.rows = fixtures.supported_rows()
        self.assets = []
        self.records = []
        for i, row in enumerate(self.rows):
            row["full_frame_review"] = "verified"
            paired = row["split"] == "test" and row["label_kind"] != "nonfish"
            if paired:
                row.update(fish_only_review="verified",background_only_review="verified")
            token = row["asset_id"]
            image = sha("synthetic-original" + token)
            self.assets.append({"asset_id":token,"original_sha256":image,"full_frame_sha256":image,
                                "fish_only_sha256":sha("synthetic-fish"+token) if paired else None,
                                "background_only_sha256":sha("synthetic-background"+token) if paired else None,
                                "primary_for_capture":True})
            if row["split"] == "train":
                self.records.append({"asset_id":token,"split":"train","aphia_id":int(row["aphia_id"]),
                                     "image_sha256":image,"feature":[float((i+j)%17) for j in range(h.FEATURES)]})
        self.write()

    def write(self):
        self.fixture.audit(self.rows)
        self.features.write_text(json.dumps({"schema":f.FEATURE_SCHEMA,
            "backbone":h.BACKBONE,"backbone_revision":h.BACKBONE_REVISION,
            "backbone_sha256":h.BACKBONE_SHA256,"preprocess":h.PREPROCESS,
            "feature_dimension":h.FEATURES,"rows":self.records}))
        try:
            versions = f._runtime_versions()
        except h.NasoFieldError:
            versions = {}
        self.att = {"schema":f.REVIEW_SCHEMA,"plan_sha256":h._digest(self.fixture.plan.read_bytes()),
                    "rationale_sha256":h._digest(self.fixture.rationale.read_bytes()),
                    "manifest_sha256":h._digest(self.fixture.manifest.read_bytes()),
                    "evidence_sha256":h._digest(self.evidence.read_bytes()),
                    "features_sha256":h._digest(self.features.read_bytes()),"fit_spec":f.FIT_SPEC,
                    "runtime_versions":versions,"assets":self.assets,**{flag:True for flag in f.REVIEW_FLAGS}}
        self.pin()

    def pin(self):
        self.review.write_text(json.dumps(self.att))
        self.args = dict(plan=self.fixture.plan,rationale=self.fixture.rationale,
                         manifest=self.fixture.manifest,review=self.review,evidence=self.evidence,
                         features=self.features,review_sha256=h._digest(self.review.read_bytes()))

    def blocked(self):
        with patch.object(f,"_fit") as fit:
            with self.assertRaises(h.NasoFieldError):
                f.build_head(**self.args)
            fit.assert_not_called()

    @unittest.skipUnless(__import__("importlib").util.find_spec("sklearn"), "optional demo dependency")
    def test_train_only_fit_and_private_summary(self):
        from sklearn.preprocessing import StandardScaler
        from sklearn.linear_model import LogisticRegression
        expected = np.array([r["feature"] for r in sorted(self.records,key=lambda r:r["asset_id"])])
        seen = {}
        sf, lf = StandardScaler.fit, LogisticRegression.fit
        def scaler(obj,X,*args,**kwargs):
            seen["scaler"] = X.copy()
            return sf(obj,X,*args,**kwargs)
        def logistic(obj,X,y,*args,**kwargs):
            seen["head"] = (X.copy(),y.copy())
            return lf(obj,X,y,*args,**kwargs)
        with patch.object(StandardScaler,"fit",scaler),patch.object(LogisticRegression,"fit",logistic):
            data,receipt,summary = f.build_head(**self.args)
        np.testing.assert_array_equal(seen["scaler"],expected)
        self.assertEqual(len(seen["head"][1]),len(self.records))
        self.assertEqual(summary["heldout_features_fitted"],0)
        self.assertFalse(summary["scientific_validation"])
        self.assertNotIn(self.records[0]["asset_id"],json.dumps(summary))
        self.assertNotIn("PRIVATE_",json.dumps(summary))
        self.assertEqual(receipt["head_sha256"],h._digest(data))
        head_path = self.root/"head.json"
        head_path.write_bytes(data)
        loaded = h.load_head(head_path,receipt["head_sha256"],self.fixture.plan,self.fixture.rationale)
        self.assertEqual(loaded.classify(expected[0])["status"],"abstain")
        self.assertIsNone(loaded.classify(expected[0])["threshold"])
        self.records.reverse()
        self.write()
        self.assertEqual(f.build_head(**self.args)[0],data)

    def test_all_review_flags_required(self):
        for flag in f.REVIEW_FLAGS:
            with self.subTest(flag=flag):
                self.att[flag] = False
                self.pin();self.blocked()
                self.att[flag] = True

    def test_hash_pinning(self):
        self.args["review_sha256"] = "0"*64
        self.blocked()
        self.pin()
        self.evidence.write_text("changed")
        self.blocked()

    def test_runtime_version_pin(self):
        self.att["runtime_versions"] = {"scikit-learn":"unapproved"}
        self.pin();self.blocked()

    def test_changed_feature_bytes(self):
        self.features.write_text(self.features.read_text()+" ")
        self.blocked()

    def test_bad_heldout_token(self):
        self.records[0]["asset_id"] = next(r["asset_id"] for r in self.rows if r["split"]=="validation")
        self.write();self.blocked()

    def test_bad_split_label_image_and_numeric_shape(self):
        original = copy.deepcopy(self.records[0])
        for key,val in (("split","test"),("aphia_id",278005),("image_sha256","0"*64),
                        ("feature",[0]),("feature",[True]*h.FEATURES)):
            self.records[0] = dict(original,**{key:val})
            self.write();self.blocked()

    def test_missing_features(self):
        self.records.pop()
        self.write();self.blocked()

    def test_duplicate_and_missing_reviews(self):
        old = self.assets[1]["original_sha256"]
        self.assets[1]["original_sha256"] = self.assets[0]["original_sha256"]
        self.write();self.blocked()
        self.assets[1]["original_sha256"] = old
        self.assets.pop()
        self.write();self.blocked()

    def test_paired_missing(self):
        a = next(a for a in self.assets if a["fish_only_sha256"])
        a["fish_only_sha256"] = None
        self.write();self.blocked()

    def test_pending_review_and_group_overlap(self):
        self.rows[0]["full_frame_review"] = "pending"
        self.write();self.blocked()
        self.rows[0]["full_frame_review"] = "verified"
        next(r for r in self.rows if r["split"]=="test")["source_group"] = self.rows[0]["source_group"]
        self.write();self.blocked()

    def test_missing_primary_and_support(self):
        self.assets[0]["primary_for_capture"] = False
        self.write();self.blocked()
        self.assets[0]["primary_for_capture"] = True
        self.rows = self.rows[:5]
        self.write();self.blocked()

    @unittest.skipUnless(__import__("importlib").util.find_spec("sklearn"), "optional demo dependency")
    def test_cli_success_private_files(self):
        output = self.root/"output"
        args = []
        for key,value in self.args.items():
            args += ["--"+key.replace("_","-"),str(value)]
        args += ["--private-output",str(output)]
        result = subprocess.run([sys.executable,"-m","finder_audit.naso_field_fit",*args],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertFalse(json.loads(result.stdout)["scientific_validation"])
        self.assertNotIn("PRIVATE_",result.stdout)
        self.assertEqual(set(p.name for p in output.iterdir()),{"head.json","receipt.json"})
        self.assertEqual(json.loads((output/"receipt.json").read_text())["head_sha256"],h._digest((output/"head.json").read_bytes()))
        again = subprocess.run([sys.executable,"-m","finder_audit.naso_field_fit",*args],capture_output=True,text=True)
        self.assertEqual(again.returncode,2)

    def test_cli_blocked_output_not_created(self):
        output = self.root/"output"
        args = []
        for key,value in self.args.items():
            args += ["--"+key.replace("_","-"),str(value)]
        args += ["--private-output",str(output)]
        args[args.index("--review-sha256")+1] = "0"*64
        result = subprocess.run([sys.executable,"-m","finder_audit.naso_field_fit",*args],capture_output=True,text=True)
        self.assertEqual(result.returncode,2)
        self.assertFalse(output.exists())
        self.assertNotIn("PRIVATE_",result.stderr)

if __name__ == "__main__":
    unittest.main()
