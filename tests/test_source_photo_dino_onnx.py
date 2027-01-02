import hashlib
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from finder_audit import source_photo_dino_onnx as o
from finder_audit import naso_field_head as h


class DinoOnnxEncoderTests(unittest.TestCase):
    def test_wrong_pin_before_runtime_import(self):
        with patch.dict(sys.modules,{'onnxruntime':None}):
            with self.assertRaisesRegex(h.NasoFieldError,'Exact parity-checked'):
                o.DinoOnnxEncoder(b'wrong weights')

    def fixture(self,raw):
        owner=self
        class Session:
            def __init__(self,model,sess_options,providers):
                owner.assertEqual(model,raw);owner.assertEqual(providers,['CPUExecutionProvider'])
                owner.assertEqual(sess_options.intra_op_num_threads,1);owner.assertEqual(sess_options.inter_op_num_threads,1)
            def get_providers(self):return ['CPUExecutionProvider']
            def get_inputs(self):return [SimpleNamespace(name='pixel_values',shape=list(o.INPUT_SHAPE),type='tensor(float)')]
            def get_outputs(self):return [SimpleNamespace(name='tokens',shape=list(o.TOKEN_SHAPE),type='tensor(float)')]
            def run(self,names,feed):
                owner.assertEqual(names,['tokens']);owner.assertEqual(feed['pixel_values'].shape,o.INPUT_SHAPE)
                owner.assertTrue(feed['pixel_values'].flags.c_contiguous)
                return [np.ones(o.TOKEN_SHAPE,dtype=np.float32)]
        fake=SimpleNamespace(__version__=o.RUNTIME_VERSION,SessionOptions=SimpleNamespace,
                             ExecutionMode=SimpleNamespace(ORT_SEQUENTIAL=0),GraphOptimizationLevel=SimpleNamespace(ORT_ENABLE_ALL=1),InferenceSession=Session)
        return fake

    def test_exact_cpu_interface_and_input_output_gate(self):
        raw=b'fixture, not a deployed weight'
        fake=self.fixture(raw)
        with patch.object(o,'GRAPH_SHA256',hashlib.sha256(raw).hexdigest()),patch.object(o,'GRAPH_BYTES',len(raw)),patch.dict(sys.modules,{'onnxruntime':fake}):
            encoder=o.DinoOnnxEncoder(raw)
            x=np.zeros(o.INPUT_SHAPE,dtype=np.float32)
            self.assertEqual(encoder.encode_pixels(x).shape,o.TOKEN_SHAPE)
            with self.assertRaises(h.NasoFieldError):encoder.encode_pixels(x.astype(np.float64))
            x[0,0,0,0]=np.nan
            with self.assertRaises(h.NasoFieldError):encoder.encode_pixels(x)
            x[0,0,0,0]=0
            with patch.object(encoder._session,'run',return_value=[np.zeros((1,256,384),dtype=np.float32)]):
                with self.assertRaises(h.NasoFieldError):encoder.encode_pixels(x)
            with patch.object(encoder,'encode_image_bytes',return_value=np.ones(o.TOKEN_SHAPE,dtype=np.float32)):
                self.assertAlmostEqual(float(np.linalg.norm(encoder.descriptor(b'fixture'))),1.0,places=6)
            fake.__version__='unexpected'
            with self.assertRaisesRegex(h.NasoFieldError,'Unverified ONNX Runtime version'):
                o.DinoOnnxEncoder(raw)
