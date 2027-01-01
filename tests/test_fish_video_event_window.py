import importlib.util
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("fish_video_event_window",
    Path(__file__).resolve().parents[1]/"experiments"/"fish_video_event_window.py")
study = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


class VideoEventWindowTests(unittest.TestCase):
    def test_rejects_unpinned_or_traversing_inputs_before_decode(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            row = {"file":"../escape.mp4","bytes":4,"sha256":"0"*64,
                   "start":"08:00","end":"08:04","document":"01:00"}
            obj = {"schema":"finder-fec-event-review-v1","source_fps":30,
                   "offset_frames":[-60,-15,0,15,60],"source_records":[row]}
            manifest = root/"manifest.json"
            with patch.object(study.subprocess,"check_output") as decode:
                for fname,digest in (("../escape.mp4","0"*64),
                                     ("clip.mp4","0"*64),("clip.mp4","wrong")):
                    row["file"]=fname
                    row["sha256"]=digest
                    (root/"clip.mp4").write_bytes(b"fake")
                    raw = json.dumps(obj).encode()
                    manifest.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        study.run(root,manifest,hashlib.sha256(raw).hexdigest())
                with self.assertRaises(ValueError):
                    study.run(root,manifest,"f"*64)
                decode.assert_not_called()


if __name__ == "__main__":
    unittest.main()
