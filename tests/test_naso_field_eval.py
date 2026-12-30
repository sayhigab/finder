"""Synthetic contract tests only, no real images, outputs or scientific metrics."""
import copy
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

import numpy as np

from finder_audit import naso_field_eval as ev
from finder_audit import naso_field_fit as fit
from finder_audit import naso_field_head as h
import test_naso_field_fit as fixtures

def digest(path):
    return h._digest(path.read_bytes())

def dump(path, obj):
    path.write_text(json.dumps(obj))
    return digest(path)


class EvaluationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            fit._runtime_versions()
        except h.NasoFieldError:
            raise unittest.SkipTest("Optional runtime needed for synthetic receipt fixture")

    def setUp(self):
        self.f = fixtures.FitTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.root = self.f.root
        self.targets = tuple(sorted({int(r["aphia_id"]) for r in self.f.rows if r["label_kind"] == "target"}))
        coeff = np.zeros((len(self.targets), h.FEATURES))
        for i in range(len(self.targets)):
            coeff[i,i] = 1
        numeric = dict(mean=[0]*h.FEATURES,scale=[1]*h.FEATURES,coef=coeff.tolist(),
                       intercept=[0]*len(self.targets))
        with patch.object(fit,"_fit",return_value=numeric):
            head, receipt, _ = fit.build_head(**self.f.args)
        self.head = self.root/"head.json"
        self.head.write_bytes(head)
        self.receipt = self.root/"receipt.json"
        dump(self.receipt, receipt)
        self.common = dict(self.f.args)
        self.common["train_features"] = self.common.pop("features")
        self.common.update(head=self.head,receipt=self.receipt,receipt_sha256=digest(self.receipt))
        self.approval_evidence = self.root/"PRIVATE_APPROVAL_EVIDENCE"
        self.approval_evidence.write_text("Synthetic engineering fixture, not genuine approval.")
        self.validation = self.root/"PRIVATE_VALIDATION_FEATURES"
        self.test = self.root/"PRIVATE_TEST_FEATURES"
        self.val_approval = self.root/"PRIVATE_VAL_APPROVAL"
        self.test_approval = self.root/"PRIVATE_TEST_APPROVAL"
        self.calibration = self.root/"PRIVATE_CALIBRATION"
        self.assets = {a["asset_id"]: a for a in self.f.assets}
        self.validation_data = self.feature_data("validation")
        self.test_data = self.feature_data("test")
        self.val_args = self.stage_args("validation",self.validation_data)

    def feature_data(self, stage):
        rows = []
        for row in self.f.rows:
            if row["split"] != stage:
                continue
            asset = self.assets[row["asset_id"]]
            for view in ev.VIEWS if stage=="test" and row["label_kind"]!="nonfish" else ev.VIEWS[:1]:
                x = [0]*h.FEATURES
                if row["label_kind"] == "target" and view != "background_only":
                    x[self.targets.index(int(row["aphia_id"]))] = 10
                rows.append({"asset_id":row["asset_id"],"split":stage,"view":view,
                             "label_kind":row["label_kind"],"aphia_id":int(row["aphia_id"]) if row["aphia_id"] else None,
                             "image_sha256":asset[view+"_sha256"],"feature":x})
        return {"schema":ev.FEATURE_SCHEMA,"backbone":h.BACKBONE,"backbone_revision":h.BACKBONE_REVISION,
                "backbone_sha256":h.BACKBONE_SHA256,"preprocess":h.PREPROCESS,"feature_dimension":h.FEATURES,
                "rows":rows}

    def stage_args(self, stage, data, calibration_sha=None, **changes):
        path = self.validation if stage=="validation" else self.test
        approval = self.val_approval if stage=="validation" else self.test_approval
        app = dict(schema=ev.APPROVAL,stage=stage,review_sha256=self.common["review_sha256"],
                   receipt_sha256=self.common["receipt_sha256"],head_sha256=digest(self.head),
                   feature_sha256=dump(path,data),approval_evidence_sha256=digest(self.approval_evidence),
                   calibration_sha256=calibration_sha,evaluation_spec=ev.EVAL_SPEC,
                   approval_effective=True,partition_not_previously_inspected_for_selection=True)
        app.update(changes)
        result = dict(self.common,approval=approval,approval_sha256=dump(approval,app),
                      approval_evidence=self.approval_evidence,features=path)
        if stage=="test":
            result.update(calibration=self.calibration,calibration_sha256=calibration_sha)
        return result

    def test_success_is_unvalidated_and_test_does_not_reselect(self):
        with patch.object(fit,"_fit",side_effect=AssertionError("no fit")):
            cal = ev.calibrate(**self.val_args)
            self.assertEqual(cal["status"],"calibration_candidate")
            self.assertFalse(cal["scientific_validation"])
            test = self.stage_args("test",self.test_data,dump(self.calibration,cal))
            with patch.object(ev,"_calibrate",side_effect=AssertionError("no reselection")):
                result = ev.evaluate(**test)
        self.assertFalse(result["release_authorized"])
        self.assertFalse(result["scientific_validation"])
        self.assertEqual(result["status"],"test_evaluated_unvalidated")
        self.assertTrue(result["numerical_heldout_metrics_computed"])
        self.assertNotIn(self.f.rows[0]["asset_id"],json.dumps(result))
        self.assertNotIn("PRIVATE_",json.dumps(result))
        self.assertEqual(result["metrics"]["global_top1"]["denominator"],
                         sum(r["split"]=="test" and r["label_kind"]=="target" for r in self.f.rows))
        self.assertIsNotNone(result["metrics"]["macro_top1"]["component_bootstrap_95"])
        self.assertEqual(set(result["confusion_counts"]),set(map(str,self.targets)))

        self.assertNotIn("closed_set_baselines",cal)
        baseline = result["closed_set_baselines"]
        expected_train = Counter(str(r["aphia_id"]) for r in self.f.rows
                                 if r["split"]=="train" and self.assets[r["asset_id"]]["primary_for_capture"])
        self.assertEqual(baseline["training_target_counts"],dict(expected_train))
        self.assertEqual(baseline["test_target_count"],result["metrics"]["global_top1"]["denominator"])
        self.assertEqual(baseline["test_representative_count"],result["test_representatives"])
        self.assertEqual(baseline["uniform"]["expected_global_top1"],1/len(self.targets))
        self.assertTrue(all(rate["value"]==1 for rate in baseline["negative_false_acceptance"].values()))

    def test_elegans_other_controls_separate_and_failure_blocks(self):
        changed = copy.deepcopy(self.validation_data)
        for r in changed["rows"]:
            if r["aphia_id"] == 278005:
                r["feature"][0] = 100
        result = ev.calibrate(**self.stage_args("validation",changed))
        self.assertEqual(result["status"],"calibration_blocked")
        self.assertIsNone(result["selection"])
        test = self.stage_args("test",self.test_data,dump(self.calibration,result))
        with patch.object(ev,"_heldout",side_effect=AssertionError("must not read test")):
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**test)

    def test_missing_approval_or_wrong_pin_before_heldout_read(self):
        for kwargs in ({"approval_effective":False},{"partition_not_previously_inspected_for_selection":False},
                       {"feature_sha256":"0"*64},{"schema":"bogus"}):
            args = self.stage_args("validation",self.validation_data,**kwargs)
            with patch.object(ev,"_heldout",side_effect=AssertionError("must not parse features")):
                with self.assertRaises(h.NasoFieldError):
                    ev.calibrate(**args)

    def test_test_frozen_calibration_pin_and_provenance(self):
        cal = ev.calibrate(**self.val_args)
        args = self.stage_args("test",self.test_data,dump(self.calibration,cal))
        args["calibration_sha256"] = "0"*64
        original = ev._pinned
        with patch.object(ev,"_pinned",wraps=original) as pinned:
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**args)
            self.assertFalse(any(call.args[-1]=="test features" for call in pinned.call_args_list))

    def test_frozen_calibration_wrong_count_even_if_newly_pinned(self):
        cal = ev.calibrate(**self.val_args)
        cal["selection"]["counts"][str(self.targets[0])]["total"] += 1
        args = self.stage_args("test",self.test_data,dump(self.calibration,cal))
        with patch.object(ev,"_heldout",side_effect=AssertionError("test inaccessible")):
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**args)

    def test_test_approval_blocked_before_opening_test_features(self):
        cal = ev.calibrate(**self.val_args)
        args = self.stage_args("test",self.test_data,dump(self.calibration,cal),approval_effective=False)
        with patch.object(ev,"_pinned",wraps=ev._pinned) as spy:
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**args)
            self.assertFalse(any(call.args[-1]=="test features" for call in spy.call_args_list))

    def test_bad_feature_identity_split_labels_and_view(self):
        for key,val in (("asset_id","0"*64),("split","train"),("aphia_id",1234),
                        ("label_kind","nonfish"),("view","fish_only"),("image_sha256","0"*64),
                        ("feature",[0])):
            changed = copy.deepcopy(self.validation_data)
            changed["rows"][0][key]=val
            with self.subTest(key=key), self.assertRaises(h.NasoFieldError):
                ev.calibrate(**self.stage_args("validation",changed))

    def test_bad_receipt_and_training_feature_hash(self):
        args = dict(self.val_args,receipt_sha256="0"*64)
        with self.assertRaises(h.NasoFieldError):
            ev.calibrate(**args)
        self.f.features.write_text(self.f.features.read_text()+" ")
        with self.assertRaises(h.NasoFieldError):
            ev.calibrate(**self.val_args)

    def test_test_pair_missing_and_wrong_approval_calibration(self):
        cal = ev.calibrate(**self.val_args)
        cal_sha=dump(self.calibration,cal)
        changed=copy.deepcopy(self.test_data)
        changed["rows"].pop()
        args=self.stage_args("test",changed,cal_sha)
        with self.assertRaises(h.NasoFieldError):
            ev.evaluate(**args)
        args=self.stage_args("test",self.test_data,cal_sha,approval_effective=False)
        with self.assertRaises(h.NasoFieldError):
            ev.evaluate(**args)

    def test_calibration_wrong_label_despite_coverage(self):
        changed=copy.deepcopy(self.validation_data)
        for row in changed["rows"]:
            if row["label_kind"]=="target":
                row["feature"]=[0]*h.FEATURES
                row["feature"][(self.targets.index(row["aphia_id"])+1)%len(self.targets)]=10
        self.assertEqual(ev.calibrate(**self.stage_args("validation",changed))["status"],"calibration_blocked")

    def test_ties_always_abstain_and_wilson_descriptive(self):
        self.assertFalse(ev._accepted(("123",0.0),0.0))
        self.assertIsNone(ev._wilson(0,0))
        self.assertGreater(ev._wilson(0,10)[1], .1)
        self.assertLess(ev._wilson(0,35)[1], .1)

    def test_closed_reference_rule_is_train_only_and_numeric_tie(self):
        targets = (19, 3)
        self.assertEqual(ev._closed_baseline_rule([19,3,19,3],targets),(3,{"3":2,"19":2}))
        self.assertEqual(ev._closed_baseline_rule([3,19,19],targets),(19,{"3":1,"19":2}))
        with self.assertRaises(h.NasoFieldError):
            ev._closed_baseline_rule([3,3],targets)
        with self.assertRaises(h.NasoFieldError):
            ev._closed_baseline_rule([19,3,111],targets)

    def test_closed_baselines_use_all_target_captures_even_head_abstentions(self):
        targets = (3,19)
        # The train majority is 19 even though most test targets are 3.
        # A closed reference accepts every row, independent of head margins,
        # predictions, number of paired views, or abundance in heldout data.
        rule = ev._closed_baseline_rule([3,19,19,19],targets)
        buckets = ["3"]*9 + ["19"]*2 + ["unseen_elegans"]*3 + ["other_unseen_congener"]*4 + ["other_fish"]*5 + ["nonfish"]*6
        rows = [{"bucket":k,"views":{"full_frame":("19",0.0),"fish_only":("3",1200.0)}} for k in buckets]
        result = ev._closed_baseline_report(rule,rows,targets)
        majority = result["majority"]
        self.assertEqual(majority["prediction_aphia_id"],19)
        self.assertEqual(majority["global_top1"],{"numerator":2,"denominator":11,"value":2/11})
        self.assertEqual(majority["macro_top1"],{"value":.5,"target_class_count":2})
        self.assertEqual(result["target_coverage"],{"numerator":11,"denominator":11,"value":1.0})
        self.assertEqual(result["target_abstentions"],0)
        self.assertEqual(majority["per_target_top1"]["3"]["denominator"],9)
        self.assertEqual(result["uniform"]["expected_macro_top1"],.5)
        self.assertEqual(result["uniform"]["expected_global_top1"],.5)
        self.assertEqual(result["uniform"]["kind"],"analytical_expectation_not_empirical")
        self.assertFalse(result["uniform"]["random_predictions_generated"])
        for key,count in zip(ev.CONTROL_BUCKETS,(3,4,5,6)):
            self.assertEqual(result["negative_false_acceptance"][key],
                             {"numerator":count,"denominator":count,"value":1.0})
        self.assertFalse(result["scientific_validation"])
        self.assertFalse(result["release_authorized"])
        self.assertEqual(result,ev._closed_baseline_report(rule,[{"bucket":k} for k in reversed(buckets)],targets))
        with self.assertRaises(h.NasoFieldError):
            ev._closed_baseline_report(rule,[r for r in rows if r["bucket"]!="nonfish"],targets)
        with self.assertRaises(h.NasoFieldError):
            ev._closed_baseline_report(rule,rows+[{"bucket":"unexpected"}],targets)

    def test_baseline_report_never_computed_before_test_gate(self):
        cal=ev.calibrate(**self.val_args)
        self.assertNotIn("closed_set_baselines",cal)
        args=self.stage_args("test",self.test_data,dump(self.calibration,cal),approval_effective=False)
        with patch.object(ev,"_closed_baseline_report",side_effect=AssertionError("no baseline test inspection")):
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**args)
        changed = copy.deepcopy(self.test_data)
        changed["rows"].pop()
        args=self.stage_args("test",changed,digest(self.calibration))
        with patch.object(ev,"_closed_baseline_report",side_effect=AssertionError("unverified test representatives")):
            with self.assertRaises(h.NasoFieldError):
                ev.evaluate(**args)

    def test_cli_test_baselines_stay_private(self):
        cal=ev.calibrate(**self.val_args)
        args=self.stage_args("test",self.test_data,dump(self.calibration,cal))
        path=self.root/"test-report.json"
        flags=[]
        for k,v in args.items():
            flags.extend(("--"+k.replace("_","-"),str(v)))
        cmd=[sys.executable,"-m","finder_audit.naso_field_eval","test",*flags,"--private-output",str(path)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(set(json.loads(p.stdout)),{"status","scientific_validation","release_authorized"})
        self.assertEqual(path.stat().st_mode & 0o777,0o600)
        result=json.loads(path.read_text())
        self.assertEqual(result["closed_set_baselines"]["test_representative_count"],result["test_representatives"])
        self.assertNotIn(self.f.rows[0]["asset_id"],path.read_text())
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)

    def test_cli_calibration_private_new_output(self):
        path=self.root/"cal.json"
        flags=[]
        for k,v in self.val_args.items():
            flags.extend(("--"+k.replace("_","-"),str(v)))
        cmd=[sys.executable,"-m","finder_audit.naso_field_eval","calibrate",*flags,"--private-output",str(path)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["status"],"calibration_candidate")
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
        self.assertNotIn("PRIVATE_",p.stdout)

if __name__ == "__main__":
    unittest.main()
