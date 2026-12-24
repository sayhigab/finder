import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image

from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata,render_metadata_report
from finder_audit.microscopy_ablation import audit_microscopy_ablation, load_baseline
from finder_audit.microscopy_tensors import TensorContract
from finder_audit.microscopy_tiffs import FIELDS


class MicroscopyAblationTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.images=self.root/"images"
        self.images.mkdir()
        self.manifest=self.root/"manifest.csv"
        self.contract=self.root/"contract.json"
        self.baseline=self.root/"baseline.json"
        self.config=self.root/"config.json"
        self.model=self.root/"model.onnx"
        self.model.write_bytes(b"mock local model for unit tests only")
        rows=[]
        for i,(plate,well,site,split,a,b) in enumerate((
            ("P","A01","1","train",8,2),("P","A01","2","train",6,0),("Q","A01","1","test",1,8))):
            for channel,value in (("PRIVATE-1",a),("PRIVATE-2",b)):
                name=f"{i}-{channel}.tif"
                Image.fromarray(np.full((2,2),value,dtype=np.uint8)).save(self.images/name)
                rows.append(("acq",plate,well,site,channel,split,name))
        with self.manifest.open("w",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows)
        self.contract.write_text(json.dumps({"schema_version":1,"layout":"NCHW","dtype":"float32","height":2,"width":2,
                   "channels":[{"channel_id":ch,"bit_depth":8,"scale":"raw_counts"} for ch in ("PRIVATE-1","PRIVATE-2")]}))
        sha=hashlib.sha256(self.contract.read_bytes()).hexdigest()
        self.config.write_text(json.dumps({"schema_version":1,"tensor_contract_sha256":sha,"output":"probabilities",
                                            "labels":["PRIVATE-A","PRIVATE-B"]}))
        self.spec={"schema_version":1,"tensor_contract_sha256":sha,"repeat_abs_tolerance":1e-6,
                   "channels":[{"channel_id":ch,"raw_value":0} for ch in ("PRIVATE-1","PRIVATE-2")]}
        self.baseline.write_text(json.dumps(self.spec))
        self.model_hash=hashlib.sha256(self.model.read_bytes()).hexdigest()
        self.inputs=[]

    def predictor(self,tensor):
        self.inputs.append(tensor.copy())
        p=0.5+(float(tensor[0,0].mean())-float(tensor[0,1].mean()))/20
        scores={"PRIVATE-A":p,"PRIVATE-B":1-p}
        label=max(scores,key=scores.get)
        return label,scores[label],scores

    def audit(self,**kwargs):
        return audit_microscopy_ablation(self.manifest,self.contract,self.images,self.model,self.config,self.baseline,
                                          trusted=True,**kwargs)

    def test_fixed_target_signed_and_well_balanced(self):
        with patch("finder_audit.microscopy_ablation.open_microscopy_onnx",return_value=(self.predictor,self.model_hash)):
            result=self.audit(max_inferences=12)
        a,b=result["channel_summary"]["all"]
        self.assertEqual(result["counts"]["inference_calls"],12)
        self.assertEqual(result["counts"]["max_repeat_drift_fraction"],0)
        self.assertEqual(a["paired_wells"],2)
        self.assertAlmostEqual(a["site_mean_drop_fraction"],(0.4+0.3-0.05)/3)
        self.assertAlmostEqual(a["well_mean_drop_fraction"],0.15)
        self.assertEqual(a["top_class_changes"],1)
        self.assertEqual(a["sites_gain_beyond_tolerance"],1)
        self.assertEqual(b["unchanged_input_sites"],1)
        self.assertEqual(b["top_class_changes"],1)
        self.assertIsNone(result["channel_summary"]["validation"][0]["site_mean_drop_fraction"])
        self.assertAlmostEqual(result["channel_summary"]["test"][0]["site_mean_drop_fraction"],-0.05)
        for i in range(0,len(self.inputs),4):
            np.testing.assert_array_equal(self.inputs[i],self.inputs[i+1])
            np.testing.assert_array_equal(self.inputs[i][0,1],self.inputs[i+2][0,1])
            np.testing.assert_array_equal(self.inputs[i][0,0],self.inputs[i+3][0,0])
            self.assertTrue((self.inputs[i+2][0,0]==0).all())
            self.assertTrue((self.inputs[i+3][0,1]==0).all())
        self.assertNotIn("PRIVATE",json.dumps(result))
        html=render_metadata_report(result,"microscopy-ablation","pt-BR")
        self.assertIn("-5,0000",html)
        self.assertNotIn("PRIVATE",html)
        self.assertIn("1e-06",html)

    def test_budget_and_baseline_fail_before_model(self):
        with patch("finder_audit.microscopy_ablation.open_microscopy_onnx",side_effect=AssertionError("must not open model")):
            with self.assertRaisesRegex(ValueError,"site budget"): self.audit(max_inferences=11)
            for spec in (
                {**self.spec,"tensor_contract_sha256":"0"*64},
                {**self.spec,"repeat_abs_tolerance":0.1},
                {**self.spec,"channels":list(reversed(self.spec["channels"]))},
                {**self.spec,"channels":[{"channel_id":"PRIVATE-1","raw_value":256},self.spec["channels"][1]]},
                {**self.spec,"channels":[{"channel_id":"PRIVATE-1","raw_value":True},self.spec["channels"][1]]}):
                self.baseline.write_text(json.dumps(spec))
                with self.assertRaises(ValueError): self.audit()

    def test_repeat_drift_fails(self):
        def drift(t):
            p=0.8 if not self.inputs else 0.79
            self.inputs.append(t.copy())
            return "PRIVATE-A",p,{"PRIVATE-A":p,"PRIVATE-B":1-p}
        with patch("finder_audit.microscopy_ablation.open_microscopy_onnx",return_value=(drift,self.model_hash)):
            with self.assertRaisesRegex(ValueError,"Unchanged repeat"):self.audit()

    def test_nonzero_baseline_preserves_declared_input_scaling(self):
        spec=json.loads(self.contract.read_text())
        spec["channels"][0]["scale"]="full_range"
        spec["channels"][1].update({"scale":"full_range","bit_depth":16})
        self.contract.write_text(json.dumps(spec))
        contract,sha=TensorContract.load(self.contract)
        self.spec["tensor_contract_sha256"]=sha
        self.spec["channels"][0]["raw_value"]=255
        self.spec["channels"][1]["raw_value"]=32768
        self.baseline.write_text(json.dumps(self.spec))
        raw,scaled,tolerance,_=load_baseline(self.baseline,contract,sha)
        self.assertEqual(raw,[255,32768])
        self.assertEqual(scaled[0],np.float32(1))
        self.assertEqual(scaled[1],np.float32(32768/65535))
        self.assertEqual(tolerance,1e-6)

    def test_noop_replacement_drift_fails(self):
        self.spec["channels"][0]["raw_value"]=8
        self.baseline.write_text(json.dumps(self.spec))
        def drift(t):
            p=0.8 if len(self.inputs)<2 else 0.79
            self.inputs.append(t.copy())
            return "PRIVATE-A",p,{"PRIVATE-A":p,"PRIVATE-B":1-p}
        with patch("finder_audit.microscopy_ablation.open_microscopy_onnx",return_value=(drift,self.model_hash)):
            with self.assertRaisesRegex(ValueError,"Unchanged channel replacement"):
                self.audit()

    def test_cli_rerender_and_model_hash(self):
        out=self.root/"out"
        with patch("finder_audit.microscopy_ablation.open_microscopy_onnx",return_value=(self.predictor,self.model_hash)):
            main(["microscopy-ablation","--metadata",str(self.manifest),"--contract",str(self.contract),
                  "--image-root",str(self.images),"--onnx-model",str(self.model),"--model-config",str(self.config),
                  "--baseline",str(self.baseline),"--max-inferences","12","--trusted-local-model","--output",str(out)])
        record,r=load_completed_metadata(out)
        self.assertEqual(record["model_artifact_sha256"],r["source_sha256"]["model"])
        self.assertEqual(record["config"]["max_inferences"],12)
        self.model.unlink()
        for path in self.images.iterdir():path.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"pt"),"--report-locale","pt-BR"])
        self.assertIn("Sensibilidade", (self.root/"pt/report.html").read_text())
        record["model_artifact_sha256"]="0"*64
        (out/"run.json").write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError,"model digest"):load_completed_metadata(out)
