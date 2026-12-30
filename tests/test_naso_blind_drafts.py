"""Synthetic draft validator contracts; never read any image or source record."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import naso_blind_drafts as d
from tools.naso_blind_review import empty_row


IDS=("0123456789abcdef","abcdef0123456789")
def bytes_jsonl(rows):
    return ("\n".join(json.dumps(row,ensure_ascii=False) for row in rows)+"\n").encode()
def index_bytes():
    return bytes_jsonl([{"id":i,"sha256":hashlib.sha256(i.encode()).hexdigest()} for i in IDS])
def row(i):
    r=empty_row(i)
    r.update({k:"O" for k in d.VISIBILITY})
    r.update(domain="underwater_live_visible",focal_subject="single_clear",focal_sufficient="yes",
             any_fish_in_frame="present",organism_type="fish",any_naso_in_frame="possible",
             best_support="",rostrum_state="short_pointed",caudal_state="forked",
             identifying_text_apparent="no",flank_state="literal synthetic flank",
             plate_state="literal synthetic plate",dorsal_state="literal synthetic dorsal",
             anal_state="literal synthetic anal",alternatives="",note="PRIVATE_NOTE_SENTINEL")
    return r

def compare(a,b,index=None):
    raw=index if index is not None else index_bytes()
    return d.compare_bytes(raw,hashlib.sha256(raw).hexdigest(),bytes_jsonl(a),bytes_jsonl(b))

class DraftContractTests(unittest.TestCase):
    def setUp(self):
        self.a=[row(i) for i in IDS]
        self.b=copy.deepcopy(self.a)
        self.b[0]["note"]="PRIVATE_OTHER_NOTE"

    def test_exact_schema_and_optional_hypothesis_blank(self):
        summary,queue=compare(self.a,self.b)
        self.assertEqual(summary["status"],"pending_human_reconciliation")
        self.assertEqual(summary["eligibility_assigned"],0)
        self.assertEqual(summary["labels_changed"],0)
        self.assertFalse(summary["truth_established"])
        self.assertFalse(summary["reader_independence_verified"])
        self.assertEqual(summary["all_index_records_pending_human_review"],2)
        self.assertEqual(summary["comparisons"]["visibility"]["head_profile"]["both_observable"],2)
        self.assertEqual(len(queue),1)
        self.assertEqual(queue[0]["literal_text_differences_not_semantic"],["note"])
        self.assertNotIn("PRIVATE_",json.dumps(summary))
        self.assertNotIn(IDS[0],json.dumps(summary))
        self.assertNotIn("PRIVATE_",json.dumps(queue))
        self.assertFalse(queue[0]["model_eligible"])

    def test_same_draft_bytes_not_truth_and_independence_flag(self):
        summary,queue=compare(self.a,self.a)
        self.assertTrue(summary["draft_bytes_identical"])
        self.assertFalse(summary["reader_independence_verified"])
        self.assertFalse(summary["truth_established"])
        self.assertEqual(summary["eligibility_assigned"],0)
        self.assertEqual(len(queue),2)
        self.assertTrue(all("identical_draft_bytes_reader_independence_unverified" in q["review_flags"] for q in queue))

    def test_identical_responses_in_different_order_not_independence(self):
        summary,queue=compare(self.a,list(reversed(self.a)))
        self.assertFalse(summary["draft_bytes_identical"])
        self.assertTrue(summary["draft_responses_identical"])
        self.assertFalse(summary["truth_established"])
        self.assertTrue(all("identical_draft_responses_reader_independence_unverified" in q["review_flags"] for q in queue))

    def test_differences_and_blinding_flag(self):
        self.b[0].update(head_profile="N",rostrum_state="",flank_pattern="I",flank_state="indeterminate",
                         best_support="Naso_possible",identifying_text_apparent="uncertain")
        summary,queue=compare(self.a,self.b)
        self.assertTrue(summary["comparison_performed"])
        q=next(q for q in queue if q["id"]==IDS[0])
        self.assertEqual(q["visibility_differences"],["head_profile","flank_pattern"])
        self.assertEqual(q["categorical_state_differences"],["rostrum_state"])
        self.assertTrue(q["optional_hypothesis_differs"])
        self.assertIn("possible_blinding_compromise_needs_review",q["review_flags"])
        self.assertNotIn("Naso_possible",json.dumps(summary))
        self.assertEqual(summary["comparisons"]["categorical_states"]["rostrum_state"]["both_observable"],1)

    def test_no_fish_apparent_absence_valid_all_I(self):
        r=copy.deepcopy(self.b[0])
        r.update({k:"I" for k in d.VISIBILITY})
        r.update(any_fish_in_frame="absent_apparent",organism_type="non_fish",
                 focal_subject="none_or_uncertain",focal_sufficient="no",any_naso_in_frame="not_visible",
                 rostrum_state="indeterminate",caudal_state="",flank_state="",plate_state="indeterminado",
                 dorsal_state="",anal_state="",best_support="non_fish")
        self.b[0]=r
        summary,_=compare(self.a,self.b)
        self.assertTrue(summary["comparison_performed"])
        r["head_profile"]="N"
        summary,queue=compare(self.a,self.b)
        self.assertFalse(summary["comparison_performed"])
        self.assertIn({"reader":"B","field":"head_profile","code":"no_recognizable_focal_fish_requires_I"},queue[0]["validation_issues"])

    def test_blank_required_mandatory_fields_block_without_imputation(self):
        self.b[0].update(domain="",focal_sufficient="",organism_type="",identifying_text_apparent="",
                         whole_lateral="",note=" ",rostrum_state="",flank_state="")
        summary,queue=compare(self.a,self.b)
        self.assertEqual(summary["status"],"draft_validation_blocked")
        self.assertIsNone(summary["comparisons"])
        fields={issue["field"] for q in queue for issue in q["validation_issues"]}
        self.assertTrue({"domain","focal_sufficient","organism_type","identifying_text_apparent",
                         "whole_lateral","note","rostrum_state","flank_state"}.issubset(fields))
        self.assertEqual(self.b[0]["rostrum_state"],"")
        self.assertEqual(summary["eligibility_assigned"],0)

    def test_visibility_and_determinate_state_conflict(self):
        self.b[0].update(head_profile="I",rostrum_state="none_visible",caudal_shape="N",caudal_state="forked",
                         plate_state="apparently absent",peduncle_plates="N")
        summary,queue=compare(self.a,self.b)
        self.assertFalse(summary["comparison_performed"])
        codes={x["code"] for x in queue[0]["validation_issues"]}
        self.assertIn("nonobservable_determinate_state",codes)
        self.assertIn("nonobservable_literal_not_indeterminate",codes)

    def test_context_conflicts_do_not_suggest_relabel(self):
        self.b[0].update(any_fish_in_frame="uncertain",any_naso_in_frame="possible",
                         focal_subject="multiple_or_ambiguous",best_support="non_fish")
        summary,queue=compare(self.a,self.b)
        codes={x["code"] for x in queue[0]["validation_issues"]}
        self.assertTrue({"focal_fish_requires_present","possible_naso_requires_fish_present",
                         "sufficient_requires_clear_focal_fish","hypothesis_inconsistent_with_context"}.issubset(codes))
        self.assertFalse(summary["comparison_performed"])
        self.assertEqual(summary["labels_changed"],0)

    def test_coverage_duplicate_extra_and_missing(self):
        extra=row("123456789abcdef0")
        self.b=[self.b[0],self.b[0],extra]
        summary,queue=compare(self.a,self.b)
        self.assertEqual(summary["validation"]["B"]["missing_index_ids"],1)
        self.assertEqual(summary["validation"]["B"]["extra_nonindex_ids"],1)
        self.assertEqual(summary["validation"]["B"]["duplicate_rows"],1)
        self.assertFalse(summary["comparison_performed"])
        self.assertEqual({q["id"] for q in queue},set(IDS))
        self.assertNotIn(extra["id"],json.dumps(queue))

    def test_text_bound_and_no_raw_value_leak(self):
        self.b[0]["note"]="😃"*2001
        summary,queue=compare(self.a,self.b)
        self.assertFalse(summary["comparison_performed"])
        self.assertIn("text_bound_or_encoding_invalid",json.dumps(queue))
        self.assertNotIn("😃",json.dumps(queue,ensure_ascii=False))
        self.b[0]["note"]="synthetic\u2028literal"
        summary,_=compare(self.a,self.b)
        self.assertTrue(summary["comparison_performed"])

    def test_unknown_fields_missing_fields_nonstring_and_pin_rejected(self):
        for change in ("extra","missing","number"):
            b=copy.deepcopy(self.b)
            if change=="extra":b[0]["source_url"]="https://example.invalid/private"
            elif change=="missing":del b[0]["note"]
            else:b[0]["note"]=1
            with self.assertRaises(d.DraftError):compare(self.a,b)
        with self.assertRaises(d.DraftError):
            d.compare_bytes(index_bytes(),"0"*64,bytes_jsonl(self.a),bytes_jsonl(self.b))

    def test_duplicate_index_sha_and_json_key_block(self):
        rows=[{"id":i,"sha256":"a"*64} for i in IDS]
        with self.assertRaises(d.DraftError):compare(self.a,self.b,bytes_jsonl(rows))
        raw=index_bytes();digest=hashlib.sha256(raw).hexdigest()
        bad=bytes_jsonl(self.b).replace(b'"id":',b'"id":"0123456789abcdef","id":',1)
        with self.assertRaises(d.DraftError):d.compare_bytes(raw,digest,bytes_jsonl(self.a),bad)


@unittest.skipUnless(os.name=="posix" and hasattr(os,"O_NOFOLLOW"),"POSIX private IO")
class PrivateIOTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        files={"PRIVATE_INDEX.jsonl":index_bytes(),"PRIVATE_A.jsonl":bytes_jsonl([row(i) for i in IDS]),
               "PRIVATE_B.jsonl":bytes_jsonl([row(i) for i in IDS])}
        for name,data in files.items():
            file=self.root/name;file.write_bytes(data);file.chmod(0o600)
        self.args={"private_root":self.root,"index":"PRIVATE_INDEX.jsonl",
                   "index_sha256":hashlib.sha256(files["PRIVATE_INDEX.jsonl"]).hexdigest(),
                   "draft_a":"PRIVATE_A.jsonl","draft_b":"PRIVATE_B.jsonl","private_output":"private_out"}

    def test_private_outputs_and_no_overwrite(self):
        result=d.reconcile_private(**self.args)
        out=self.root/"private_out"
        self.assertEqual(out.stat().st_mode & 0o777,0o700)
        self.assertEqual({p.name for p in out.iterdir()},{"summary.json","discordance-queue.jsonl"})
        for p in out.iterdir():self.assertEqual(p.stat().st_mode & 0o777,0o600)
        self.assertEqual(result,json.loads((out/"summary.json").read_text()))
        with self.assertRaises(d.DraftError):d.reconcile_private(**self.args)

    def test_pin_checked_before_draft_read(self):
        with patch.object(d,"_private_read",wraps=d._private_read) as read:
            with self.assertRaises(d.DraftError):
                d.reconcile_private(**dict(self.args,index_sha256="0"*64))
            self.assertEqual([c.args[-1] for c in read.call_args_list],["blind index"])
        self.assertFalse((self.root/"private_out").exists())

    def test_owner_only_symlinks_hardlinks_outside_git_and_distinct(self):
        from finder_audit.naso_field_head import NasoFieldError
        p=self.root/self.args["draft_a"]
        p.chmod(0o644)
        with self.assertRaises(NasoFieldError):d.reconcile_private(**self.args)
        p.chmod(0o600)
        link=self.root/"link.jsonl";link.symlink_to(p)
        with self.assertRaises(NasoFieldError):d.reconcile_private(**dict(self.args,draft_a=link.name))
        link.unlink();os.link(p,link)
        with self.assertRaises(NasoFieldError):d.reconcile_private(**self.args)
        link.unlink()
        with self.assertRaises(d.DraftError):d.reconcile_private(**dict(self.args,draft_b=self.args["draft_a"]))
        (self.root/".git").mkdir()
        with self.assertRaises(NasoFieldError):d.reconcile_private(**self.args)
        self.assertFalse((self.root/"private_out").exists())

    def test_cli_valid_and_invalid_draft_no_raw_output(self):
        def invoke():
            args=[]
            for key,value in self.args.items():args.extend(("--"+key.replace("_","-"),str(value)))
            return subprocess.run([sys.executable,"-m","tools.naso_blind_drafts",*args],capture_output=True,text=True)
        p=invoke()
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertNotIn("PRIVATE_",p.stdout)
        self.assertNotIn(IDS[0],p.stdout)
        self.args["private_output"]="private_out2"
        broken=[row(i) for i in IDS];broken[0]["note"]=""
        (self.root/self.args["draft_b"]).write_bytes(bytes_jsonl(broken))
        p=invoke()
        self.assertEqual(p.returncode,2)
        self.assertEqual(json.loads(p.stdout)["status"],"draft_validation_blocked")
        self.assertNotIn("PRIVATE_",p.stdout+p.stderr)

if __name__=="__main__":
    unittest.main()
