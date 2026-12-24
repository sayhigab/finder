import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.microscopy_sites import audit_microscopy_sites, FIELDS, WELL_FIELDS
from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata, render_metadata_report


class MicroscopySiteTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.wells = self.root/"wells.csv"
        self.files = self.root/"files.csv"
        self.channels = self.root/"channels.csv"
        self.write(self.wells, WELL_FIELDS, [("PRIVATE-P","A01","train"),("PRIVATE-P","A02","test"),
                                                 ("PRIVATE-Q","A01","validation")])
        self.write(self.channels, ("channel_id",), [("1",),("2",)])
        self.rows = [
            ("a","PRIVATE-P","A01","1","1","PRIVATE-a"),
            ("a","PRIVATE-P","A01","1","2","PRIVATE-b"),
            ("b","PRIVATE-P","A01","1","1","PRIVATE-c"),
            ("b","PRIVATE-P","A01","1","2","PRIVATE-d"),
            ("a","PRIVATE-P","A01","2","1","PRIVATE-e"),
            ("a","PRIVATE-P","A01","2","1","PRIVATE-f"),
            ("a","PRIVATE-P","A01","2","3","PRIVATE-g"),
            ("a","PRIVATE-P","A02","1","1","PRIVATE-e"),
            ("a","PRIVATE-P","A02","1","2","PRIVATE-h"),
            ("a","PRIVATE-Z","A03","1","7","PRIVATE-h"),
        ]
        self.write(self.files,FIELDS,self.rows)

    @staticmethod
    def write(path, fields, rows):
        with path.open("w",newline="",encoding="utf-8") as f:
            writer=csv.writer(f); writer.writerow(fields); writer.writerows(rows)

    def audit(self):
        return audit_microscopy_sites(self.wells,self.files,self.channels)

    def test_counts_acquisitions_and_incomplete_slots(self):
        with patch("urllib.request.urlopen",side_effect=AssertionError("No network allowed")):
            r=self.audit()
        c=r["counts"]
        expected={"well_records":3,"wells_with_inventory":2,"wells_without_inventory":1,
                  "total_inventory_rows":10,"inventory_rows":9,"unbound_inventory_rows":1,
                  "wells_with_multiple_acquisitions":1,"observed_sites":4,"complete_observed_sites":2,
                  "missing_expected_channel_slots":1,"duplicate_channel_slot_rows":1,
                  "unexpected_channel_rows":1,"reused_file_references":2,"cross_split_file_references":1,
                  "sites_with_reused_references":2,"observed_acquisition_well_pairs":3}
        for key,value in expected.items():
            self.assertEqual(c[key],value,key)
        self.assertEqual(r["observed_sites_per_acquisition_well_histogram"],[
            {"observed_sites":1,"acquisition_well_pairs":2},{"observed_sites":2,"acquisition_well_pairs":1}])
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertNotIn("PRIVATE",render_metadata_report(r,"microscopy-sites","pt-BR"))

    def test_empty_inventory_is_not_complete(self):
        self.write(self.files,FIELDS,[])
        r=self.audit()
        self.assertEqual(r["counts"]["wells_without_inventory"],3)
        self.assertEqual(r["counts"]["complete_observed_sites"],0)
        self.assertEqual(r["observed_sites_per_acquisition_well_histogram"],[])

    def test_invalid_contracts(self):
        self.write(self.channels,("channel_id",),[("1",),("1",)])
        with self.assertRaises(ValueError): self.audit()
        self.write(self.channels,("channel_id",),[("1",)])
        self.write(self.files,FIELDS,[(*self.rows[0][:-1],"")])
        with self.assertRaises(ValueError): self.audit()
        self.write(self.files,FIELDS,self.rows)
        with patch("finder_audit.microscopy_sites.MAX_ROWS",2):
            with self.assertRaises(ValueError): self.audit()

    def test_cli_offline_rerender(self):
        out=self.root/"audit"
        main(["microscopy-sites","--metadata",str(self.wells),"--inventory",str(self.files),
              "--channels",str(self.channels),"--output",str(out),"--report-locale","pt-BR"])
        record,result=load_completed_metadata(out)
        self.assertEqual(record["metadata_source_sha256"],result["source_sha256"])
        for p in (self.wells,self.files,self.channels): p.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Complete observed sites",(self.root/"en/report.html").read_text())
        self.assertIn("Sítios observados completos",(out/"report.html").read_text())
