import json
from pathlib import Path
import tempfile
import unittest
from finder_audit.provenance import stable_digest,record_run,file_sha256

class ProvenanceTests(unittest.TestCase):
    def test_hash_is_stable_and_sensitive(self):
        self.assertEqual(stable_digest({"a":1,"b":2}),stable_digest({"b":2,"a":1}))
        self.assertNotEqual(stable_digest({"a":1}),stable_digest({"a":2}))

    def test_success_hashes_only_named_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);manifest=root/"manifest.csv";manifest.write_text("example")
            out=root/"run"
            with record_run(out,{"command":"scan"},manifest=manifest):
                (out/"scan.json").write_text("{}")
                (out/"private.txt").write_text("secret")
            result=json.loads((out/"run.json").read_text())
            self.assertEqual(result["status"],"FINISHED")
            self.assertEqual(result["manifest_sha256"],file_sha256(manifest))
            self.assertEqual(set(result["artifacts"]),{"scan.json"})
            self.assertNotIn(str(root),(out/"run.json").read_text())

    def test_failure_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"run"
            with self.assertRaises(ValueError):
                with record_run(out,{"command":"demo"}):
                    raise ValueError("private absolute path")
            result=json.loads((out/"run.json").read_text())
            self.assertEqual(result["status"],"FAILED")
            self.assertEqual(result["error_type"],"ValueError")
            self.assertNotIn("private absolute path",(out/"run.json").read_text())
            with self.assertRaises(FileExistsError):
                with record_run(out,{"command":"other"}): pass
