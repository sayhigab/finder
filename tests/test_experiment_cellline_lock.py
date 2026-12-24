"""Offline checks for experiment lock and no-download gates."""
import importlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
try:
    pilot=importlib.import_module("cpjump1_cellline")
finally:
    sys.path.pop(0)


class TestCelllineLock(unittest.TestCase):
    def test_fetch_requires_lock(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pilot,"read_url") as network:
            with self.assertRaisesRegex(ValueError,"lock is required"):
                pilot.fetch(Path(d))
            network.assert_not_called()

    def test_changed_selection_rejected_before_network(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pilot,"read_url") as network:
            p=Path(d)
            for name in pilot.LOCK_FILES:
                (p/name).write_text(name,encoding="utf-8")
            pilot.seal(p)
            pilot.check_lock(p)
            (p/"labels.csv").write_text("different",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"Selection lock changed"):
                pilot.fetch(p)
            network.assert_not_called()


if __name__=="__main__":
    unittest.main()
