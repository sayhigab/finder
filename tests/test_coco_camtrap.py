import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.coco_camtrap import audit_coco_camtrap


class CocoCamtrapTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.metadata = self.root/"metadata.json"
        self.plan = self.root/"plan.csv"
        self.data = {
            "images": [
                {"id": "a", "file_name": "PRIVATE/path.jpg", "location": "PRIVATE_A", "seq_id": "PRIVATE_1", "frame_num": 0, "seq_num_frames": 2},
                {"id": "b", "file_name": "PRIVATE/path.jpg", "location": "PRIVATE_B", "seq_id": "PRIVATE_1", "frame_num": 0, "seq_num_frames": 2},
                {"id": "c", "file_name": "other.jpg", "seq_id": "PRIVATE_2", "frame_num": 2, "seq_num_frames": 1},
                {"id": "d", "file_name": "d.jpg"},
            ],
            "annotations": [
                {"id": "r1", "image_id": "a", "category_id": 1, "sequence_level_annotation": True},
                {"id": "r2", "image_id": "b", "category_id": 1, "sequence_level_annotation": True},
                {"id": "r3", "image_id": "b", "category_id": 2, "sequence_level_annotation": False, "bbox": [0,0,1,1]},
                {"id": "r4", "image_id": "c", "category_id": 1},
            ],
            "categories": [{"id": 1, "name": "PRIVATE_TAXON"}, {"id": 2, "name": "PRIVATE_TAXON2"}],
        }
        self.write()
        self.plan.write_text("image_id,split\na,train\nb,test\nc,validation\nd,test\n")

    def write(self):
        self.metadata.write_text(json.dumps(self.data))

    def test_metadata_scope_sequence_and_split(self):
        with patch("urllib.request.urlopen", side_effect=AssertionError("no network")):
            r = audit_coco_camtrap(self.metadata, self.plan)
        self.assertEqual(r["counts"]["image_records"], 4)
        self.assertEqual(r["counts"]["images_without_location"], 2)
        self.assertEqual(r["counts"]["images_without_sequence"], 1)
        self.assertEqual(r["counts"]["images_with_multiple_category_ids"], 1)
        self.assertEqual(r["counts"]["images_with_sequence_level_annotations"], 2)
        self.assertEqual(r["counts"]["images_with_unspecified_annotation_scope"], 1)
        self.assertEqual(r["annotation_scope_counts"], {"sequence": 2, "image": 1, "unspecified": 1})
        self.assertEqual(r["box_field_presence"], {"absent": 3, "absolute": 1})
        self.assertEqual(r["sequence_diagnostics"]["multiple_locations"], 1)
        self.assertEqual(r["sequence_diagnostics"]["duplicate_frame_ordinals"], 1)
        self.assertEqual(r["sequence_diagnostics"]["out_of_range_ordinals"], 1)
        self.assertEqual(r["split_plan"]["cross_split_location_ids"], 0)
        self.assertEqual(r["split_plan"]["cross_split_sequence_ids"], 1)
        self.assertEqual(r["split_plan"]["image_records_in_cross_split_sequences"], 2)
        self.assertEqual(r["split_plan"]["cross_split_exact_file_references"], 1)
        self.assertEqual(r["annotation_support"]["support_by_annotation_scope"]["sequence"]["declared_sequence_support"]["category_unit_pairs"],1)
        self.assertEqual(r["annotation_support"]["support_by_annotation_scope"]["image"]["categories"],1)
        self.assertNotIn("PRIVATE", json.dumps(r))
        self.assertIsNone(audit_coco_camtrap(self.metadata)["split_plan"])

    def test_ordinal_conventions_do_not_rewrite_source(self):
        # Complete 1-based group plus a complete 0-based singleton.
        self.data["images"][0]["frame_num"] = 1
        self.data["images"][1]["frame_num"] = 2
        self.data["images"][2]["frame_num"] = 0
        self.write()
        before = self.metadata.read_bytes()
        r = audit_coco_camtrap(self.metadata)
        self.assertEqual(r["sequence_diagnostics"]["out_of_range_ordinals"],1)
        self.assertEqual(r["complete_sequence_ordinal_conventions"],{
            "complete_zero_based":1, "complete_one_based":1,
            "complete_neither":0, "not_comparable":0})
        self.assertEqual(self.metadata.read_bytes(),before)
        self.data["images"][1]["seq_num_frames"] = 3
        self.write()
        r = audit_coco_camtrap(self.metadata)
        self.assertEqual(r["complete_sequence_ordinal_conventions"]["not_comparable"],1)

    def test_duplicate_ids_and_missing_references(self):
        self.data["images"].append(self.data["images"][0])
        self.write()
        with self.assertRaisesRegex(ValueError, "duplicate identifier"):
            audit_coco_camtrap(self.metadata)
        self.data["images"].pop()
        self.data["annotations"][0]["image_id"] = "not_present"
        self.write()
        with self.assertRaisesRegex(ValueError, "missing image/category reference"):
            audit_coco_camtrap(self.metadata)

    def test_unsafe_reference_and_bad_flag(self):
        for path in ("../x.jpg", "https://private.invalid/x.jpg", "C:/x.jpg", ""):
            self.data["images"][0]["file_name"] = path
            self.write()
            with self.assertRaises(ValueError):
                audit_coco_camtrap(self.metadata)
        self.data["images"][0]["file_name"] = "a.jpg"
        self.data["annotations"][0]["sequence_level_annotation"] = "false"
        self.write()
        with self.assertRaisesRegex(ValueError, "annotation flag"):
            audit_coco_camtrap(self.metadata)

    def test_plan_must_cover_every_image_and_no_duplicate(self):
        for plan in ("a,train\n", "a,test\na,train\n", "x,test\n", "a,val\n"):
            self.plan.write_text("image_id,split\n"+plan)
            with self.assertRaises(ValueError):
                audit_coco_camtrap(self.metadata,self.plan)

    def test_missing_sequence_not_a_shared_key_and_typed_ids(self):
        self.data["images"][0]["seq_id"] = 1
        self.data["images"][1]["seq_id"] = "1"
        self.data["images"][2].pop("seq_id")
        self.write()
        r = audit_coco_camtrap(self.metadata,self.plan)
        self.assertEqual(r["counts"]["sequences"], 2)
        self.assertEqual(r["split_plan"]["cross_split_sequence_ids"], 0)

    def test_cli_hashes_and_privacy(self):
        out = self.root/"out"
        repo = Path(__file__).resolve().parents[1]
        result = subprocess.run([sys.executable,"-m","finder_audit","coco-camtrap","--metadata",
                         str(self.metadata),"--split-plan",str(self.plan),"--output",str(out)],
                         cwd=repo,env={**os.environ,"PYTHONPATH":str(repo/"src")},
                         capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        payload = (out/"coco_camtrap.json").read_bytes()
        run = json.loads((out/"run.json").read_text())
        self.assertEqual(run["status"],"FINISHED")
        self.assertEqual(run["metadata_source_sha256"],json.loads(payload)["source_sha256"])
        self.assertEqual(run["artifacts"]["coco_camtrap.json"]["sha256"],hashlib.sha256(payload).hexdigest())
        self.assertNotIn(b"PRIVATE",payload)
