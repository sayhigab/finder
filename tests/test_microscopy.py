import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.microscopy import FIELDS, audit_microscopy_wells
from finder_audit.metadata_report import render_metadata_report, load_completed_metadata


class MicroscopyTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/"wells.csv"
        self.rows=[
            ("PRIVATE_P1","A01","PRIVATE_B1","known","PRIVATE_CELL","PRIVATE_MOD","PRIVATE_X","PRIVATE_T","1","train"),
            ("PRIVATE_P1","A02","PRIVATE_B1","known","PRIVATE_CELL","PRIVATE_MOD","PRIVATE_X","PRIVATE_T","2","test"),
            ("PRIVATE_P2","A01","PRIVATE_B1","known","PRIVATE_CELL","PRIVATE_OTHER","PRIVATE_X","PRIVATE_T","1","validation"),
            ("PRIVATE_P3","A01","","ambiguous","PRIVATE_CELL","PRIVATE_OTHER","PRIVATE_Y","","1","test"),
            ("PRIVATE_P4","A01","","unknown","PRIVATE_OTHER_CELL","PRIVATE_MOD","PRIVATE_Y","","1","train"),
        ]
        self.write()

    def write(self):
        with self.path.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(self.rows)

    def test_distinct_units_and_unknown_not_joined(self):
        with patch("urllib.request.urlopen",side_effect=AssertionError("Must stay offline")):
            r=audit_microscopy_wells(self.path)
        c=r["counts"]
        self.assertEqual((c["well_records"],c["plates"],c["known_batches"]),(5,4,1))
        self.assertEqual(c["wells_with_ambiguous_batch"],1)
        self.assertEqual(c["wells_with_unknown_batch"],1)
        self.assertEqual(c["wells_without_declared_target"],2)
        self.assertEqual(c["perturbations"],4)
        self.assertEqual(c["declared_targets"],1)
        self.assertEqual(c["contexts"],5)
        overlap=r["split_plan"]["overlap_by_unit"]
        self.assertEqual(overlap["plates"]["shared_units"],1)
        self.assertEqual(overlap["plates"]["well_records_in_shared_units"],2)
        self.assertEqual(overlap["known_batches"]["shared_units"],1)
        self.assertEqual(overlap["known_batches"]["well_records_in_shared_units"],3)
        self.assertEqual(overlap["perturbations"]["shared_units"],1)
        self.assertEqual(overlap["declared_targets"]["validation_test"],1)
        self.assertEqual(r["split_plan"]["split_summary"]["test"]["perturbations_absent_from_train"],1)
        self.assertNotIn("PRIVATE",json.dumps(r))
        html=render_metadata_report(r,"microscopy-wells","pt-BR")
        self.assertIn("Poços com lote ambíguo",html)
        self.assertIn("Treino / teste",html)
        self.assertNotIn("PRIVATE",html)

    def test_duplicate_and_conflicting_plate_identity_fail(self):
        original=self.rows[:]
        for row in (
            original[0],
            ("PRIVATE_P1","A03","PRIVATE_B2","known",*original[0][4:]),
            ("PRIVATE_P3","A02","PRIVATE_B2","ambiguous",*original[3][4:]),
            ("PRIVATE_P4","A02","","known",*original[4][4:]),
            ("PRIVATE_P9","A01","","unknown",*original[0][4:-1],"bad"),
        ):
            self.rows=original+[row]
            self.write()
            with self.assertRaises(ValueError):
                audit_microscopy_wells(self.path)
        self.rows=original
        self.write()
        with patch("finder_audit.microscopy.MAX_ROWS",2):
            with self.assertRaises(ValueError): audit_microscopy_wells(self.path)
        with patch("finder_audit.microscopy.MAX_BYTES",10):
            with self.assertRaises(ValueError): audit_microscopy_wells(self.path)

    def test_cli_and_verified_rerender(self):
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        def cli(*args):
            return subprocess.run([sys.executable,"-m","finder_audit",*map(str,args)],
                                  cwd=repo,env=env,capture_output=True,text=True)
        out=self.root/"run"
        result=cli("microscopy-wells","--metadata",self.path,"--output",out,"--report-locale","pt-BR")
        self.assertEqual(result.returncode,0,result.stderr)
        record,r=load_completed_metadata(out)
        self.assertEqual(record["status"],"FINISHED")
        self.assertEqual(r["counts"]["well_records"],5)
        self.path.unlink()
        result=cli("render-metadata-report","--run",out,"--output",self.root/"en","--report-locale","en")
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertIn("Wells with ambiguous batch",(self.root/"en/report.html").read_text())
