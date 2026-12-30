"""Synthetic blind reader declarations only, not species or visual validation."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit.naso_reconcile import (
    reconcile_naso_readers, VISIBILITY_FIELDS, STATE_FIELDS,
)


def token(ordinal):
    # Fictional tokens only. Real blind IDs must be generated independently and
    # carry no identity information; format checks do not attest randomness.
    return hashlib.sha256(f"synthetic-{ordinal}".encode()).hexdigest()[:16]


def row(ordinal, visible="O", rostrum="short_pointed", caudal="forked"):
    return {"id": token(ordinal), **dict.fromkeys(VISIBILITY_FIELDS, visible),
            "rostrum_state": rostrum, "caudal_state": caudal}


class NasoReconcileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.first = self.root / "PRIVATE_FIRST_NAME.jsonl"
        self.second = self.root / "PRIVATE_SECOND_NAME.jsonl"

    def tearDown(self):
        self.temp.cleanup()

    def store(self, path, rows):
        path.write_text("".join(json.dumps(r) + "\n" for r in rows),encoding="utf-8")

    def run_reconcile(self, first, second):
        self.store(self.first, first)
        self.store(self.second, second)
        return reconcile_naso_readers(self.first, self.second)

    def test_order_independent_visibility_pair_counts(self):
        a = [row(1), row(2, "N", "indeterminate", "indeterminate"),
             row(3, "I", "indeterminate", "indeterminate"), row(4, "I", "indeterminate", "indeterminate")]
        b = [row(4, "O"), row(2, "N", "indeterminate", "indeterminate"),
             row(1), row(3, "I", "indeterminate", "indeterminate")]
        result = self.run_reconcile(a,b)
        self.assertEqual(result["paired_records"],4)
        for field in VISIBILITY_FIELDS:
            v = result["visibility"][field]
            self.assertEqual(v["reader_a_counts"],{"O":1,"N":1,"I":2})
            self.assertEqual(v["reader_b_counts"],{"O":2,"N":1,"I":1})
            self.assertEqual(v["both_observable"],1)
            self.assertEqual(v["exact_agreement"],3)
            self.assertEqual(v["disagreement"],1)
            self.assertEqual(v["paired_counts_a_by_b"]["I"]["O"],1)
            self.assertEqual(sum(sum(x.values()) for x in v["paired_counts_a_by_b"].values()),4)
        self.assertFalse(result["scientific_accuracy_measured"])
        self.assertFalse(result["expert_diagnosis_validated"])
        self.assertFalse(result["reader_independence_verified"])

    def test_state_agreement_only_when_observable_and_determinate(self):
        a = [row(1), row(2), row(3, rostrum="indeterminate", caudal="indeterminate"),
             row(4, rostrum="indeterminate", caudal="indeterminate"),
             row(5,"N","none_visible","rounded"), row(6,"I","indeterminate","indeterminate")]
        b = [row(1), row(2, rostrum="bulbous",caudal="lunate"), row(3),
             row(4, rostrum="indeterminate",caudal="indeterminate"),
             row(5, "N","none_visible","rounded"), row(6)]
        result = self.run_reconcile(a,b)
        for field,current_visibility in (("rostrum_state","head_profile"),("caudal_state","caudal_shape")):
            s = result["categorical_states"][field]
            self.assertEqual(s["visibility_field"],current_visibility)
            self.assertEqual(s["paired"],6)
            self.assertEqual(s["both_observable"],4)
            self.assertEqual(s["not_jointly_observable"],2)
            self.assertEqual(s["both_observable_at_least_one_indeterminate"],2)
            self.assertEqual(s["both_observable_both_indeterminate"],1)
            self.assertEqual(s["both_observable_literal_agreement"],2)
            self.assertEqual(s["both_observable_literal_disagreement"],2)
            self.assertEqual(s["both_observable_both_determinate"],2)
            self.assertEqual(s["determinate_exact_agreement"],1)
            self.assertEqual(s["determinate_disagreement"],1)
            self.assertEqual(s["nonobservable_with_determinate_state"],{"reader_a":1,"reader_b":1})
        self.assertEqual(result["categorical_states"]["rostrum_state"]
                         ["both_observable_state_pairs_a_by_b"]["none_visible"]["none_visible"],0)

    def test_categorical_visibility_uses_corresponding_region(self):
        a, b = row(1), row(1)
        a["head_profile"] = "N"
        b["caudal_shape"] = "I"
        result = self.run_reconcile([a],[b])
        self.assertEqual(result["categorical_states"]["rostrum_state"]["both_observable"],0)
        self.assertEqual(result["categorical_states"]["caudal_state"]["both_observable"],0)
        self.assertEqual(result["visibility"]["whole_lateral"]["both_observable"],1)

    def test_allowed_state_literals_and_private_extra_fields(self):
        a, b = [], []
        for i, state in enumerate(STATE_FIELDS["rostrum_state"][1]):
            r = row(i,rostrum=state)
            s = deepcopy(r); r["PRIVATE_A_Note"] = "PRIVATE_A_SOURCE"
            s["PRIVATE_B_Note"] = "PRIVATE_B_SOURCE"
            a.append(r);b.append(s)
        for i, state in enumerate(STATE_FIELDS["caudal_state"][1],10):
            r = row(i,caudal=state)
            a.append(r); b.append(deepcopy(r))
        result = self.run_reconcile(a,b)
        data = json.dumps(result)
        self.assertNotIn("PRIVATE_",data)
        for r in a:
            self.assertNotIn(r["id"],data)

    def test_reject_duplicate_missing_and_extra_blind_ids(self):
        for a,b,message in (([row(1),row(1)],[row(1)],"Duplicate blind ID"),
                            ([row(1)],[row(1),row(1)],"Duplicate blind ID"),
                            ([row(1),row(2)],[row(1)],"identical unique blind ID"),
                            ([row(1)],[row(2)],"identical unique blind ID"),
                            ([],[],"empty reader file")):
            with self.subTest(a=len(a),b=len(b),message=message):
                with self.assertRaisesRegex(ValueError,message):
                    self.run_reconcile(a,b)

    def test_reject_missing_fields_malformed_values_and_nontext_extras(self):
        for field,value in (("id","PRIVATE_INVALID_ID"),("whole_lateral","PRIVATE_INVALID_OBS"),
                            ("head_profile",["O"]),("rostrum_state","PRIVATE_UNKNOWN"),
                            ("caudal_state","emarginate"),("extra_notes",{"private":"text"})):
            r = row(1);r[field]=value
            with self.subTest(field=field):
                with self.assertRaises(ValueError) as caught:
                    self.run_reconcile([r],[row(1)])
                self.assertNotIn("PRIVATE_",str(caught.exception))
        r = row(1); del r["peduncle_plates"]
        with self.assertRaisesRegex(ValueError,"Missing required"):
            self.run_reconcile([r],[row(1)])

    def test_reject_duplicate_json_key_blank_line_bad_json_and_same_file(self):
        self.store(self.second,[row(1)])
        for line in ('{"id":"PRIVATE_A","id":"PRIVATE_B"}\n','\n',
                     "{ private text ...\n",'NaN\n'):
            self.first.write_text(line,encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                reconcile_naso_readers(self.first,self.second)
            self.assertNotIn("PRIVATE_",str(caught.exception))
            self.assertNotIn("private text",str(caught.exception))
        with self.assertRaisesRegex(ValueError,"distinct"):
            reconcile_naso_readers(self.second,self.second)

    def test_cli_hashes_inputs_and_artifact_without_private_values_paths(self):
        a,b = row(1),row(1,rostrum="bulbous")
        a["note"]="PRIVATE_FIRST_NOTE";b["notes"]="PRIVATE_SECOND_NOTE"
        self.store(self.first,[a]);self.store(self.second,[b])
        out = self.root / "PRIVATE_OUTPUT_NAME"
        src = str(Path(__file__).resolve().parents[1]/"src")
        cmd = [sys.executable,"-m","finder_audit","naso-reconcile",
               "--reader-a",str(self.first),"--reader-b",str(self.second),"--output",str(out)]
        completed = subprocess.run(cmd,env=dict(os.environ,PYTHONPATH=src),cwd=self.root,
                                   check=True,capture_output=True,text=True)
        report = (out/"naso_reconciliation.json").read_bytes()
        record = json.loads((out/"run.json").read_text())
        self.assertEqual(record["status"],"FINISHED")
        self.assertEqual(record["config"]["reader_a_sha256"],
                         hashlib.sha256(self.first.read_bytes()).hexdigest())
        self.assertEqual(record["config"]["reader_b_sha256"],
                         hashlib.sha256(self.second.read_bytes()).hexdigest())
        self.assertEqual(record["artifacts"]["naso_reconciliation.json"]["sha256"],
                         hashlib.sha256(report).hexdigest())
        combined = report.decode() + json.dumps(record) + completed.stdout + completed.stderr
        self.assertNotIn("PRIVATE_",combined)
        self.assertNotIn(a["id"],combined)
        self.assertNotIn(str(self.root),combined)

    def test_cli_failed_validation_keeps_only_hashes_and_error_type(self):
        a = row(1); a["head_profile"]="PRIVATE_INVALID_VALUE"
        self.store(self.first,[a]);self.store(self.second,[row(1)])
        out = self.root / "PRIVATE_FAILURE"
        src = str(Path(__file__).resolve().parents[1]/"src")
        completed = subprocess.run([sys.executable,"-m","finder_audit","naso-reconcile",
                     "--reader-a",str(self.first),"--reader-b",str(self.second),"--output",str(out)],
                     env=dict(os.environ,PYTHONPATH=src),cwd=self.root,capture_output=True,text=True)
        self.assertNotEqual(completed.returncode,0)
        self.assertNotIn("PRIVATE_INVALID_VALUE",completed.stderr)
        result = (out/"run.json").read_text()
        record = json.loads(result)
        self.assertEqual(record["status"],"FAILED")
        self.assertEqual(record["error_type"],"ValueError")
        self.assertFalse((out/"naso_reconciliation.json").exists())
        self.assertNotIn("PRIVATE_",result)
        self.assertNotIn(a["id"],result)


if __name__ == "__main__":
    unittest.main()
