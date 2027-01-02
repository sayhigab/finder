"""Deterministic engineering-gate tests; never treat them as fish validation."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

import numpy as np
from experiments import acanthurus_dino_onnx_parity as parity


class DinoONNXParityTests(unittest.TestCase):
    def test_all_tokens_and_cross_item_geometry(self):
        a=np.zeros(parity.SHAPE,dtype=np.float32);a[0,:,0]=1
        b=a.copy();b[0,11,12]=.125
        # Identical CLS even when a patch token has materially changed.
        result=parity.compare_outputs([a]*28,[b]+[a]*27)
        self.assertEqual(result['max_abs_all_tokens'],.125)
        self.assertEqual(result['min_cls_cosine'],1.)
        self.assertEqual(result['max_pairwise_cosine_drift'],0.)
        bad=a.copy();bad[0,1,1]=np.nan
        with self.assertRaises(ValueError):parity.compare_outputs([a]*28,[bad]+[a]*27)
        with self.assertRaises(ValueError):parity.compare_outputs([a]*27,[a]*27)
        with self.assertRaises(ValueError):parity.tensor(a.astype(np.float64))

    def test_representation_disagreement_blocks_quantized_gate(self):
        metrics=dict(max_abs_all_tokens=0.0001,min_cls_cosine=.999999,max_pairwise_cosine_drift=.00001)
        ranks={'mixed':{'modes':{m:{'complete_list_changes':0} for m in ('whole','crop','fusion')}}}
        self.assertTrue(parity.criterion('ort_fp32',metrics,ranks,1.,1.)['passes_predeclared_engineering_gate'])
        self.assertTrue(parity.criterion('ort_dynamic_int8',metrics,ranks,.26,.7)['passes_predeclared_engineering_gate'])
        self.assertFalse(parity.criterion('ort_dynamic_int8',metrics,ranks,.26,.81)['passes_predeclared_engineering_gate'])
        ranks['mixed']['modes']['crop']['complete_list_changes']=1
        self.assertFalse(parity.criterion('ort_dynamic_int8',metrics,ranks,.26,.7)['passes_predeclared_engineering_gate'])
        self.assertFalse(parity.criterion('ort_fp32',metrics,ranks,1.,1.)['passes_predeclared_engineering_gate'])
        with self.assertRaises(ValueError):parity.criterion('ort_fp32',metrics,ranks,0.,1.)

    @unittest.skipUnless(importlib.util.find_spec('onnx') is not None,'ONNX optional')
    def test_static_shape_and_external_tensor_gate(self):
        import onnx
        from onnx import helper,numpy_helper,TensorProto
        inp=helper.make_tensor_value_info('pixel_values',TensorProto.FLOAT,list(parity.INPUT));out=helper.make_tensor_value_info('tokens',TensorProto.FLOAT,list(parity.SHAPE))
        t=numpy_helper.from_array(np.zeros(parity.SHAPE,dtype=np.float32),'value')
        graph=helper.make_graph([helper.make_node('Identity',['value'],['tokens'])],'fixture',[inp],[out],[t])
        model=helper.make_model(graph,opset_imports=[helper.make_opsetid('',17)])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'fixture.onnx';p.write_bytes(model.SerializeToString());raw,meta=parity.graph_bytes(p,onnx)
            self.assertEqual(meta['bytes'],len(raw));self.assertEqual(meta['nodes'],1)
            with self.assertRaises(ValueError):parity.graph_bytes(p,onnx,True)
            model.graph.input[0].type.tensor_type.shape.dim[0].dim_value=2;p.write_bytes(model.SerializeToString())
            with self.assertRaises(ValueError):parity.graph_bytes(p,onnx)
            model.graph.input[0].type.tensor_type.shape.dim[0].dim_value=1
            onnx.external_data_helper.set_external_data(model.graph.initializer[0],location='elsewhere.bin')
            p.write_bytes(model.SerializeToString())
            with self.assertRaises(ValueError):parity.graph_bytes(p,onnx)
