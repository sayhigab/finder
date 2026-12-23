import tempfile
from pathlib import Path
import unittest
from finder_audit.iwildcam import audit_iwildcam_metadata

HEADER="split,filename,y,location_remapped,sequence_remapped\n"

class IWildCamTests(unittest.TestCase):
    def test_split_identity_and_overlap(self):
        rows="""train,a.jpg,0,1,1
id_val,b.jpg,0,1,2
id_test,c.jpg,1,1,3
val,d.jpg,0,2,4
test,e.jpg,1,3,5
"""
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"metadata.csv";p.write_text(HEADER+rows)
            result=audit_iwildcam_metadata(p)
            self.assertEqual(result["camera_overlap_train_id_val"],1)
            self.assertEqual(result["camera_overlap_train_ood_test"],0)
            self.assertEqual(result["split_summary"]["test"]["classes_absent_from_train"],1)
            self.assertEqual(result["missing_official_splits"],[])
            self.assertEqual(result["cross_split_sequence_count"],0)

    def test_leak_flags(self):
        rows="train,a.jpg,0,1,1\ntest,a.jpg,0,1,1\nval,c.jpg,1,2,1\n"
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"metadata.csv";p.write_text(HEADER+rows)
            result=audit_iwildcam_metadata(p)
            self.assertEqual(result["camera_overlap_train_ood_test"],1)
            self.assertEqual(result["cross_split_filename_count"],1)
            self.assertEqual(result["cross_split_sequence_count"],1)
            self.assertEqual(result["sequence_ids_spanning_multiple_cameras"],1)

    def test_unknown_and_unsafe(self):
        for row in ("bogus,a.jpg,0,1,1","train,../a.jpg,0,1,1","train,a.jpg,-1,1,1"):
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/"metadata.csv";p.write_text(HEADER+row+"\n")
                with self.assertRaises(ValueError): audit_iwildcam_metadata(p)
