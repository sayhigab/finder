import csv
from io import BytesIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, TiffImagePlugin
from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata, render_metadata_report
from finder_audit.microscopy_tiffs import audit_microscopy_tiffs, inspect_tiff, FIELDS


def encode(array, compression="raw", **kwargs):
    out=BytesIO()
    Image.fromarray(array).save(out,format="TIFF",compression=compression,**kwargs)
    return out.getvalue()


class MicroscopyTiffTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.images=self.root/"images"
        self.images.mkdir()
        self.manifest=self.root/"manifest.csv"
        self.channels=self.root/"channels.csv"
        self.channels.write_text("channel_id\n1\n2\n")
        self.array=np.array([[0,256,65535],[1000,3000,40000]],dtype=np.uint16)
        (self.images/"a.tif").write_bytes(encode(self.array))
        (self.images/"b.tif").write_bytes(encode(self.array+1))
        (self.images/"c.tif").write_bytes(encode(self.array,compression="tiff_lzw"))
        (self.images/"d.tif").write_bytes(encode(np.zeros((3,2),dtype=np.uint8)))
        self.rows=[
            ("acq","PRIVATE-P","A01","1","1","train","a.tif"),
            ("acq","PRIVATE-P","A01","1","2","train","b.tif"),
            ("acq","PRIVATE-Q","A01","1","1","test","c.tif"),
            ("acq","PRIVATE-Q","A01","1","2","test","d.tif"),
        ]
        self.write_rows(self.rows)

    def write_rows(self,rows):
        with self.manifest.open("w",encoding="utf-8",newline="") as f:
            w=csv.writer(f); w.writerow(FIELDS); w.writerows(rows)

    def audit(self):
        return audit_microscopy_tiffs(self.manifest,self.channels,self.images)

    def test_exact_uint16_and_endian_equality(self):
        a=inspect_tiff(encode(self.array))
        b=inspect_tiff(encode(self.array.astype(">u2"),compression="tiff_lzw"))
        self.assertEqual(a,(3,2,16,b[3]))
        self.assertNotEqual(a[3],inspect_tiff(encode(self.array.astype(np.uint8)))[3])
        self.assertNotEqual(a[3],inspect_tiff(encode(self.array.reshape(3,2)))[3])

    def test_groups_shape_depth_and_split(self):
        result=self.audit()
        counts=result["counts"]
        for key,value in {"decoded_tiffs":4,"sixteen_bit_tiffs":3,"eight_bit_tiffs":1,
                          "observed_sites":2,"complete_geometry_sites":1,"sites_with_shape_mismatch":1,
                          "sites_with_mixed_bit_depth":1,"repeated_byte_groups":0,
                          "cross_split_pixel_groups":1,"repeated_pixel_groups":1}.items():
            self.assertEqual(counts[key],value,key)
        self.assertNotIn("PRIVATE",json.dumps(result))
        html=render_metadata_report(result,"microscopy-tiffs","pt-BR")
        self.assertNotIn("Nenhuma foto foi aberta",html)
        self.assertNotIn("PRIVATE",html)
        # Same bytes in a distinct local file must remain observable as a group.
        (self.images/"c.tif").write_bytes((self.images/"a.tif").read_bytes())
        self.assertEqual(self.audit()["counts"]["cross_split_byte_groups"],1)

    def test_unexpected_and_missing(self):
        self.write_rows([self.rows[0],(*self.rows[1][:4],"3",*self.rows[1][5:])])
        c=self.audit()["counts"]
        self.assertEqual(c["missing_expected_channel_slots"],1)
        self.assertEqual(c["unexpected_channel_rows"],1)
        self.assertEqual(c["complete_geometry_sites"],0)

    def test_reject_unsupported_tiffs(self):
        rgb=encode(np.zeros((4,4,3),dtype=np.uint8))
        out=BytesIO()
        Image.fromarray(self.array).save(out,format="TIFF",save_all=True,
                                        append_images=[Image.fromarray(self.array)])
        orient=TiffImagePlugin.ImageFileDirectory_v2();orient[274]=3
        for raw in (rgb,out.getvalue(),encode(self.array,tiffinfo=orient),b"no tiff",
                    encode(np.zeros((2,3),dtype=np.float32)),encode(self.array)[:40]):
            with self.subTest(length=len(raw)),self.assertRaises((ValueError,OSError,SyntaxError)):
                inspect_tiff(raw)

    def test_reject_bindings_and_budgets(self):
        for rows in (
            self.rows+[self.rows[0]],
            [self.rows[0],(*self.rows[1][:-1],"../a.tif")],
            [self.rows[0],(*self.rows[1][:-1],"a.tif")],
            [self.rows[0],(*self.rows[1][:5],"test",self.rows[1][-1])],
        ):
            self.write_rows(rows)
            with self.assertRaises(ValueError): self.audit()
        self.write_rows(self.rows)
        for name,value in (("MAX_FILES",2),("MAX_FILE_BYTES",10),("MAX_TOTAL_BYTES",10),
                           ("MAX_PIXELS",2),("MAX_TOTAL_PIXELS",8)):
            with patch("finder_audit.microscopy_tiffs."+name,value),self.assertRaises(ValueError):
                self.audit()

    def test_cli_rerender_without_images(self):
        out=self.root/"out"
        main(["microscopy-tiffs","--metadata",str(self.manifest),"--channels",str(self.channels),
              "--image-root",str(self.images),"--output",str(out),"--report-locale","pt-BR"])
        record,result=load_completed_metadata(out)
        self.assertEqual(record["metadata_source_sha256"],result["source_sha256"])
        for p in self.images.iterdir(): p.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Local TIFF channel preflight",(self.root/"en/report.html").read_text())
