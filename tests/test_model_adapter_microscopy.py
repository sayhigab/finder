import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from finder_audit.cli import main
from finder_audit.metadata_report import load_completed_metadata
from finder_audit.microscopy_onnx import MicroscopyModelConfig, audit_microscopy_onnx, open_microscopy_onnx
from finder_audit.microscopy_tensors import open_microscopy_tensors
from finder_audit.microscopy_tiffs import FIELDS

HAS_ONNX=all(importlib.util.find_spec(m) for m in ("onnx","onnxruntime"))


class MicroscopyOnnxConfigTests(unittest.TestCase):
    def test_config_strict_and_explicit_trust(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"model.json"
            config={"schema_version":1,"tensor_contract_sha256":"a"*64,
                    "labels":["PRIVATE-L1","PRIVATE-L2"],"output":"logits"}
            path.write_text(json.dumps(config))
            c,h=MicroscopyModelConfig.load(path)
            self.assertEqual(h,hashlib.sha256(path.read_bytes()).hexdigest())
            for changed in ({"labels":["X","X"]},{"schema_version":True},
                            {"tensor_contract_sha256":"BAD"},{"output":"softmax"},
                            {"extra":1}):
                path.write_text(json.dumps({**config,**changed}))
                with self.assertRaises(ValueError): MicroscopyModelConfig.load(path)
            with self.assertRaises(ValueError):
                audit_microscopy_onnx("missing","missing","missing","missing","missing")


@unittest.skipUnless(HAS_ONNX,"onnx and onnxruntime optional")
class MicroscopyOnnxTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.images=self.root/"images";self.images.mkdir()
        self.manifest=self.root/"manifest.csv"
        self.contract=self.root/"contract.json"
        self.config=self.root/"config.json"
        self.model=self.root/"model.onnx"
        self.rows=[]
        a=np.array([[0,65535],[32768,12345]],dtype=np.uint16)
        b=np.array([[0,255],[128,128]],dtype=np.uint8)
        for s,(split,p) in enumerate((("train","P1"),("test","P2")),1):
            for ch,arr in (("a",a),("b",b)):
                filename=f"{s}-{ch}.tif"
                Image.fromarray(arr).save(self.images/filename)
                self.rows.append(("PRIVATE-A",p,"A01","1",ch,split,filename))
        with self.manifest.open("w",newline="") as f:
            w=csv.writer(f);w.writerow(FIELDS);w.writerows(self.rows)
        self.contract.write_text(json.dumps({"schema_version":1,"layout":"NCHW","dtype":"float32","height":2,"width":2,
                           "channels":[{"channel_id":"b","bit_depth":8,"scale":"full_range"},
                                       {"channel_id":"a","bit_depth":16,"scale":"full_range"}]}))
        self.spec={"schema_version":1,"tensor_contract_sha256":hashlib.sha256(self.contract.read_bytes()).hexdigest(),
                   "labels":["PRIVATE-L1","PRIVATE-L2"],"output":"logits"}
        self.config.write_text(json.dumps(self.spec))
        self.graph()

    def graph(self,channels=2,output_classes=2,probability=False,external=False,bad_probs=False):
        import onnx
        from onnx import helper,numpy_helper,TensorProto
        input=helper.make_tensor_value_info("x",TensorProto.FLOAT,[1,channels,2,2])
        output=helper.make_tensor_value_info("y",TensorProto.FLOAT,[1,output_classes])
        weights=np.arange(1,channels*output_classes+1,dtype=np.float32).reshape(channels,output_classes)/4
        tensor=numpy_helper.from_array(weights,name="w")
        if external:
            onnx.external_data_helper.set_external_data(tensor,location="missing-private.bin")
            tensor.ClearField("raw_data")
        nodes=[helper.make_node("ReduceMean",["x"],["m"],axes=[2,3],keepdims=0),
               helper.make_node("MatMul",["m","w"],["z" if probability else "y"])]
        if probability: nodes.append(helper.make_node("Softmax",["z"],["y"],axis=1))
        init=[tensor]
        if bad_probs:
            nodes=[helper.make_node("Constant",[],["y"],value=numpy_helper.from_array(np.array([[2,-1]],dtype=np.float32)))]
            init=[]
        graph=helper.make_graph(nodes,"fixture",[input],[output],init)
        model=helper.make_model(graph,opset_imports=[helper.make_opsetid("",13)],ir_version=8)
        self.model.write_bytes(model.SerializeToString())
        return weights

    def audit(self):
        return audit_microscopy_onnx(self.manifest,self.contract,self.images,self.model,self.config,trusted=True)

    def test_logits_and_probability_compatibility_with_independent_math(self):
        for probabilities in (False,True):
            weights=self.graph(probability=probabilities)
            self.spec["output"]="probabilities" if probabilities else "logits"
            self.config.write_text(json.dumps(self.spec))
            contract,hashes,samples=open_microscopy_tensors(self.manifest,self.contract,self.images)
            config,_=MicroscopyModelConfig.load(self.config)
            predict,h=open_microscopy_onnx(self.model,contract,hashes["contract"],config,trusted=True)
            sample=next(samples)
            logits=sample.tensor.astype(np.float64).mean(axis=(2,3))@weights
            probs=np.exp(logits-logits.max());probs/=probs.sum()
            prediction=predict(sample.tensor)
            np.testing.assert_allclose(list(prediction[2].values()),probs[0],rtol=1e-6,atol=1e-7)
            self.assertEqual(h,hashlib.sha256(self.model.read_bytes()).hexdigest())
            report=self.audit()
            self.assertEqual(report["counts"]["checked_sites"],2)
            self.assertEqual(report["counts"]["configured_class_count"],2)
            self.assertNotIn("PRIVATE",json.dumps(report))

    def test_incompatible_config_shape_and_nonprobabilities_rejected(self):
        self.config.write_text(json.dumps({**self.spec,"tensor_contract_sha256":"0"*64}))
        with patch("finder_audit.microscopy_onnx._single_file_model",side_effect=AssertionError("Must reject before reading model")):
            with self.assertRaises(ValueError):self.audit()
        self.config.write_text(json.dumps(self.spec))
        for c,k in ((3,2),(2,3)):
            self.graph(channels=c,output_classes=k)
            with self.assertRaises(ValueError):self.audit()
        self.graph(bad_probs=True)
        self.config.write_text(json.dumps({**self.spec,"output":"probabilities"}))
        with self.assertRaises(ValueError):self.audit()

    def test_external_weights_rejected_without_runtime(self):
        self.graph(external=True)
        with patch("onnxruntime.InferenceSession",side_effect=AssertionError("Must not load external weights")):
            with self.assertRaisesRegex(ValueError,"External ONNX"):self.audit()

    def test_runtime_input_check_and_site_budget(self):
        contract,hashes,samples=open_microscopy_tensors(self.manifest,self.contract,self.images)
        config,_=MicroscopyModelConfig.load(self.config)
        predict,_=open_microscopy_onnx(self.model,contract,hashes["contract"],config,trusted=True)
        for arr in (np.zeros((1,3,2,2),np.float32),np.zeros((1,2,2,2),np.float64),
                    np.full((1,2,2,2),np.nan,np.float32)):
            with self.assertRaises(ValueError):predict(arr)
        with patch("finder_audit.microscopy_onnx.MAX_SITES",1):
            with self.assertRaises(ValueError):self.audit()

    def test_cli_report_offline_rerender(self):
        out=self.root/"run"
        main(["microscopy-onnx","--metadata",str(self.manifest),"--contract",str(self.contract),
              "--image-root",str(self.images),"--onnx-model",str(self.model),"--model-config",str(self.config),
              "--trusted-local-model","--output",str(out),"--report-locale","pt-BR"])
        record,r=load_completed_metadata(out)
        self.assertEqual(record["model_artifact_sha256"],r["source_sha256"]["model"])
        self.assertEqual(record["metadata_source_sha256"],r["source_sha256"])
        html=(out/"report.html").read_text()
        self.assertNotIn("PRIVATE",html)
        self.assertIn("sem rótulos de referência",html)
        self.model.unlink()
        for path in self.images.iterdir():path.unlink()
        main(["render-metadata-report","--run",str(out),"--output",str(self.root/"en")])
        self.assertIn("Local ONNX classifier compatibility check",(self.root/"en/report.html").read_text())
        record["model_artifact_sha256"]="0"*64
        (out/"run.json").write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError,"model digest"):
            load_completed_metadata(out)
