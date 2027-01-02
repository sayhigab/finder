"""Explicit development-only DINOv2 FP32 ONNX encoder, not identification.

Only the exact locally reproduced, parity-checked graph is admitted. No model
is bundled, downloaded, or substituted; the production query stays unchanged.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from . import naso_field_head as h

GRAPH_SHA256='f012208167b8c368806a8e2ca9ae4566045facb1efa0806a09dd3fd8a1b3a356'
GRAPH_BYTES=88_453_520
RUNTIME_VERSION='1.22.1'
INPUT_SHAPE=(1,3,224,224)
TOKEN_SHAPE=(1,257,384)
USAGE='development_only_not_independent'


class DinoOnnxEncoder:
    def __init__(self,raw):
        # Integrity before importing, parsing or constructing any runtime.
        if (type(raw) is not bytes or len(raw)!=GRAPH_BYTES
            or hashlib.sha256(raw).hexdigest()!=GRAPH_SHA256):
            raise h.NasoFieldError('Exact parity-checked FP32 ONNX graph required')
        try:
            import onnxruntime as ort
        except (ImportError,OSError,RuntimeError):
            raise h.NasoFieldError('Optional pinned ONNX CPU runtime unavailable; no automatic installation') from None
        if ort.__version__!=RUNTIME_VERSION:
            raise h.NasoFieldError('Unverified ONNX Runtime version')
        options=ort.SessionOptions();options.intra_op_num_threads=1;options.inter_op_num_threads=1
        options.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
        options.graph_optimization_level=ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self._session=ort.InferenceSession(raw,sess_options=options,providers=['CPUExecutionProvider'])
        inputs,outputs=self._session.get_inputs(),self._session.get_outputs()
        if (self._session.get_providers()!=['CPUExecutionProvider'] or len(inputs)!=1 or len(outputs)!=1
            or inputs[0].name!='pixel_values' or outputs[0].name!='tokens'
            or tuple(inputs[0].shape)!=INPUT_SHAPE or tuple(outputs[0].shape)!=TOKEN_SHAPE
            or inputs[0].type!='tensor(float)' or outputs[0].type!='tensor(float)'):
            raise h.NasoFieldError('Unexpected pinned ONNX runtime contract')

    @classmethod
    def from_file(cls,path):
        with Path(path).open('rb') as stream:raw=stream.read(GRAPH_BYTES+1)
        return cls(raw)

    def encode_pixels(self,pixels):
        if (not isinstance(pixels,np.ndarray) or pixels.shape!=INPUT_SHAPE
            or pixels.dtype!=np.float32 or not np.isfinite(pixels).all()):
            raise h.NasoFieldError('Expected one finite preprocessed FP32 224 image')
        out,=self._session.run(['tokens'],{'pixel_values':np.ascontiguousarray(pixels)})
        if (not isinstance(out,np.ndarray) or out.shape!=TOKEN_SHAPE
            or out.dtype!=np.float32 or not np.isfinite(out).all()):
            raise h.NasoFieldError('Invalid static encoder output')
        return out.copy()

    def encode_image_bytes(self,raw):
        return self.encode_pixels(h.preprocess_image_bytes(raw))

    def descriptor(self,raw):
        vec=self.encode_image_bytes(raw)[0,0]
        norm=np.linalg.norm(vec)
        if not np.isfinite(norm) or norm<=0:raise h.NasoFieldError('Invalid CLS vector norm')
        return vec/norm


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',type=Path,required=True)
    p.add_argument('--usage',required=True,choices=[USAGE])
    a=p.parse_args(argv)
    try:
        if sys.stdin.isatty():p.error('Supply one JPEG/PNG via binary stdin')
        raw=sys.stdin.buffer.read(h.MAX_IMAGE_BYTES+1)
        # Validate image and graph before loading a runtime or using tensors.
        pixels=h.preprocess_image_bytes(raw)
        encoder=DinoOnnxEncoder.from_file(a.graph);tokens=encoder.encode_pixels(pixels)
        norm=np.linalg.norm(tokens[0,0])
        if not np.isfinite(norm) or norm<=0:raise h.NasoFieldError('Invalid CLS vector norm')
    except Exception:
        print('Development ONNX encoder blocked: invalid graph, image or CPU runtime.',file=sys.stderr)
        return 2
    print(json.dumps({'schema':'finder-dino-onnx-encoder-smoke-v1','usage':USAGE,'status':'embedding_only',
                      'graph_sha256':GRAPH_SHA256,'runtime_version':RUNTIME_VERSION,
                      'token_shape':list(TOKEN_SHAPE),'cls_dimensions':h.FEATURES,'cpu_only':True,
                      'identified_taxon':None,'confidence':None,'model_eligible':False,
                      'scientific_validation':False,'training_performed':False},sort_keys=True,indent=2))
    return 0


if __name__=='__main__':sys.exit(main())
