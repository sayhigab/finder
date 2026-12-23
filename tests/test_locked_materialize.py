import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("materialize_locked",Path(__file__).resolve().parents[1]/"experiments/materialize_locked.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class LockedMaterializeTests(unittest.TestCase):
    def test_dedupe_keeps_training_and_reports_exact_test_attrition(self):
        def row(i,role,orig,resized):
            return {"record":{"image_id":i,"role":role},"original_decoded_sha256":orig,"resized_decoded_sha256":resized}
        rows=[row("a","train","A","A2"),row("b","seen_test","A","B2"),
              row("c","heldout_test","C","A2"),row("d","heldout_test","D","D2")]
        keep,removed=module.deduplicate(rows)
        self.assertEqual([x["record"]["image_id"] for x in keep],["a","d"])
        self.assertEqual([x["image_id"] for x in removed],["b","c"])
