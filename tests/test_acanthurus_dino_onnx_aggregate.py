"""Synthetic checkpoint aggregation, no source data."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import acanthurus_dino_onnx_aggregate as a

class AggregateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for backend in ("torch","onnx"):
            for start in range(0,28,4):
                stop=start+4
                modes={}
                for mode,lo,hi in (("whole",0,14),("whole_crop",14,28)):
                    n=max(0,min(stop,hi)-max(start,lo))
                    if n:modes[mode]={"queries":n,"nominal_candidate_entries":n}
                t={"backend":backend,"segment_start":start,"segment_stop":stop,
                   "query_calls":4,"query_originals":14,"ordered_slot_sha256":["a"*64]*4,
                   "semantic_receipt_sha256":"b"*64,"plan_sha256":a.PLAN,
                   "registry_sha256":a.RP,"boxes_sha256":a.BP,"holds_sha256":a.HP,
                   "actual_cli_equal":True if start==0 else None,
                   "held_exact_blocked_before_decode":True if start==0 else None,
                   "absent_optional_modules":sorted(a.OPTIONAL) if backend=="onnx" else [],
                   "modes":modes,**dict.fromkeys(("scientific_validation","independence_certified","training_performed","model_eligible"),False)}
                (self.root/f"{backend}-{start}-{stop}.json").write_text(json.dumps(t))
    def test_full_coverage(self):
        r=a.aggregate(self.root)
        self.assertEqual(r["matched_semantic_receipts"],28)
        self.assertEqual(r["mode_aggregate_per_backend"]["whole"]["queries"],14)
        self.assertTrue(r["held_exact_blocked_before_decode_both"])
        self.assertNotIn("hashes",r)
    def test_digest_mismatch_fails(self):
        p=self.root/"onnx-16-20.json";t=json.loads(p.read_text());t["ordered_slot_sha256"][0]="c"*64
        p.write_text(json.dumps(t))
        with self.assertRaises(ValueError):a.aggregate(self.root)
    def test_missing_segment_fails(self):
        (self.root/"torch-24-28.json").unlink()
        with self.assertRaises(FileNotFoundError):a.aggregate(self.root)
