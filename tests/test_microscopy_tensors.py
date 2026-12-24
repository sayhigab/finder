import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata, render_metadata_report
from finder_audit.microscopy_tensors import TensorContract, audit_microscopy_tensors, open_microscopy_tensors
from finder_audit.microscopy_tiffs import FIELDS


class MicroscopyTensorTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.images=self.root/"images"
        self.images.mkdir()
        self.manifest=self.root/"manifest.csv"
        self.contract=self.root/"contract.json"
        self.a=np.array([[0,256,65535],[1,1024,40000]],dtype=np.uint16)
        self.b=np.array([[0,1,255],[3,128,200]],dtype=np.uint8)
        for i,arr in enumerate((self.a,self.b,self.a,self.b),1):
            Image.fromarray(arr).save(self.images/f"{i}.tiff")
        self.rows=[
            ("PRIVATE-A","P1","A01","1","wide","train","1.tiff"),
            ("PRIVATE-A","P1","A01","1","narrow","train","2.tiff"),
            ("PRIVATE-B","P2","A01","2","wide","test","3.tiff"),
            ("PRIVATE-B","P2","A01","2","narrow","test","4.tiff")]
        self.spec={"schema_version":1,"layout":"NCHW","dtype":"float32",
                   "height":2,"width":3,"channels":[
                       {"channel_id":"narrow","bit_depth":8,"scale":"raw_counts"},
                       {"channel_id":"wide","bit_depth":16,"scale":"full_range"}]}
        self.write(self.rows,self.spec)

    def write(self,rows,spec):
        with self.manifest.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)
        self.contract.write_text(json.dumps(spec),encoding="utf-8")

    def audit(self):
        return audit_microscopy_tensors(self.manifest,self.contract,self.images)

    def test_explicit_order_scaling_and_duplicate_tensor_groups(self):
        contract,hashes,samples=open_microscopy_tensors(self.manifest,self.contract,self.images)
        sample=next(samples)
        self.assertEqual(sample.tensor.shape,(1,2,2,3))
        self.assertEqual(sample.tensor.dtype,np.float32)
        self.assertTrue(sample.tensor.flags.c_contiguous)
        np.testing.assert_array_equal(sample.tensor[0,0],self.b.astype(np.float32))
        np.testing.assert_array_equal(sample.tensor[0,1],(self.a.astype(np.float64)/65535).astype(np.float32))
        np.testing.assert_array_equal(np.rint(sample.tensor[0,1].astype(np.float64)*65535),self.a)
        result=self.audit()
        self.assertEqual(result["counts"]["prepared_sites"],2)
        self.assertEqual(result["counts"]["cross_split_tensor_groups"],1)
        self.assertEqual(result["counts"]["tensor_values"],24)
        self.assertNotIn("PRIVATE",json.dumps(result))
        original=result["source_sha256"]["ordered_input_tensor_digests"]
        self.write(list(reversed(self.rows)),self.spec)
        self.assertEqual(self.audit()["source_sha256"]["ordered_input_tensor_digests"],original)
        self.assertNotEqual(self.audit()["source_sha256"]["metadata"],hashes["metadata"])
        self.write(self.rows,{**self.spec,"channels":list(reversed(self.spec["channels"]))})
        self.assertNotEqual(self.audit()["source_sha256"]["ordered_input_tensor_digests"],original)

    def test_all_uint16_values_round_trip(self):
        values=np.arange(65536,dtype=np.uint16).reshape(256,256)
        Image.fromarray(values).save(self.images/"1.tiff")
        spec={**self.spec,"height":256,"width":256,"channels":[self.spec["channels"][1]]}
        self.write([self.rows[0]],spec)
        arr=next(open_microscopy_tensors(self.manifest,self.contract,self.images)[2]).tensor[0,0]
        self.assertEqual(len(np.unique(arr)),65536)
        np.testing.assert_array_equal(arr,(values.astype(np.float64)/65535).astype(np.float32))
        np.testing.assert_array_equal(np.rint(arr.astype(np.float64)*65535),values)

    def test_incomplete_or_extra_channel_fails_before_decoding(self):
        for rows in ([self.rows[0]],self.rows+[("PRIVATE-A","P1","A01","1","extra","train","3.tiff")]):
            self.write(rows,self.spec)
            with patch("finder_audit.microscopy_tiffs.decode_tiff",side_effect=AssertionError("No decode allowed")):
                with self.assertRaises(ValueError): self.audit()

    def test_wrong_shape_or_depth_rejected(self):
        for spec in ({**self.spec,"height":3,"width":2},
                     {**self.spec,"channels":[self.spec["channels"][0],
                       {"channel_id":"wide","bit_depth":8,"scale":"full_range"}]}):
            self.write(self.rows,spec)
            with self.assertRaises(ValueError): self.audit()

    def test_invalid_contract_and_budgets(self):
        for spec in ({**self.spec,"layout":"NHWC"},{**self.spec,"schema_version":True},
                     {**self.spec,"width":True},{**self.spec,"channels":[self.spec["channels"][0]]*2},
                     {**self.spec,"channels":[{**self.spec["channels"][0],"scale":"auto"}]},
                     {**self.spec,"channels":[{**self.spec["channels"][0],"mean":0}]}):
            self.write(self.rows,spec)
            with self.assertRaises(ValueError): TensorContract.load(self.contract)
        self.contract.write_text('{"height":2,"height":3}')
        with self.assertRaises(ValueError): TensorContract.load(self.contract)
        self.write(self.rows,self.spec)
        for symbol,value in (("finder_audit.microscopy_tensors.MAX_TENSOR_BYTES",10),
                             ("finder_audit.microscopy_tiffs.MAX_TOTAL_PIXELS",10)):
            with patch(symbol,value),self.assertRaises(ValueError): self.audit()

    def test_cli_report_offline_rerender(self):
        out=self.root/"out"
        main(["microscopy-tensors","--metadata",str(self.manifest),"--contract",str(self.contract),
              "--image-root",str(self.images),"--output",str(out),"--report-locale","pt-BR"])
        record,result=load_completed_metadata(out)
        self.assertEqual(record["metadata_source_sha256"],result["source_sha256"])
        html=render_metadata_report(result,"microscopy-tensors","pt-BR")
        self.assertIn("Tensores de sítios preparados",html)
        self.assertNotIn("Nenhuma foto foi aberta",html)
        self.assertNotIn("PRIVATE",html)
        for f in self.images.iterdir(): f.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Local multichannel tensor preflight",(self.root/"en/report.html").read_text())
