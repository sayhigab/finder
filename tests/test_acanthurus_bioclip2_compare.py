"""Synthetic tests for frozen large-model comparison; no model download."""
import unittest
import os
import tempfile
from pathlib import Path
import hashlib
from unittest.mock import patch
import numpy as np
from experiments import acanthurus_bioclip2_compare as a


class BioCLIP2ComparisonTest(unittest.TestCase):
    def test_pinned_bad_config_stops_before_model_load(self):
        with patch.object(a.v,"_private_read",return_value=b"wrong") as read, patch.object(a.b,"runtime") as runtime:
            with self.assertRaises(a.h.NasoFieldError):
                a.load_model(None)
        read.assert_called_once()
        runtime.assert_not_called()

    def test_comparison_uses_only_allowed_rows_and_counts_b_to_t(self):
        rows=[{"taxon":{"name":"Acanthurus bahianus"},"sha256":"0"*64},
              {"taxon":{"name":"Acanthurus bahianus"},"sha256":"1"*64},
              {"taxon":{"name":"Acanthurus tractus"},"sha256":"2"*64},
              {"taxon":{"name":"Acanthurus bahianus"},"sha256":"3"*64}]
        features=[{view:{a.METHOD:np.array(x)} for view in a.VIEWS}
                  for x in [(1.,0.),(0.,1.),(1.,0.),(1.,0.)]]
        result=a.compare(rows,features,[(0,[1,2])],methods=[a.METHOD])
        for view in a.VIEWS:
            m=result[view][a.METHOD]
            self.assertEqual((m["queries"],m["nearest_nominal_hits"],m["centroid_nominal_hits"]),(1,0,0))
            self.assertEqual((m["bahianus_to_tractus_nearest"],m["bahianus_to_tractus_centroid"]),(1,1))

    def test_centroid_uses_normalized_mean_and_ties_are_deterministic(self):
        rows=[{"taxon":{"name":"Acanthurus bahianus"},"sha256":"0"*64},
              {"taxon":{"name":"Acanthurus bahianus"},"sha256":"1"*64},
              {"taxon":{"name":"Acanthurus tractus"},"sha256":"2"*64},
              {"taxon":{"name":"Acanthurus bahianus"},"sha256":"3"*64}]
        vectors=[(1.,0.),(.8,.6),(.8,.6),(.8,-.6)]
        features=[{view:{a.METHOD:np.array(x)} for view in a.VIEWS} for x in vectors]
        result=a.compare(rows,features,[(0,[2,3,1])],methods=[a.METHOD])
        self.assertEqual(result["whole"][a.METHOD]["nearest_nominal_hits"],1)
        self.assertEqual(result["whole"][a.METHOD]["centroid_nominal_hits"],1)

    def test_weight_digest_and_same_descriptor(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"open_clip_model.safetensors"
            path.write_bytes(b"fixture")
            path.chmod(0o600)
            fd=os.open(tmp,os.O_DIRECTORY)
            try:
                with patch.object(a,"WEIGHTS_BYTES",7),patch.object(a,"WEIGHTS",hashlib.sha256(b"fixture").hexdigest()):
                    with a.verified_weight_file(fd) as same:
                        self.assertEqual(Path(same).read_bytes(),b"fixture")
                    path.chmod(0o644)
                    with self.assertRaises(a.h.NasoFieldError),a.verified_weight_file(fd):
                        pass
                    path.chmod(0o600)
                    path.write_bytes(b"changed")
                    with self.assertRaises(a.h.NasoFieldError),a.verified_weight_file(fd):
                        pass
            finally:
                os.close(fd)

    def test_stream_hash_portable_and_bounded(self):
        import io
        payload=b"prefix"+b"x"*(2*1024*1024+13)
        class Bounded(io.BytesIO):
            def read(self,n=-1):
                if n<0 or n>1024*1024:
                    raise AssertionError("unbounded read")
                return super().read(n)
        stream=Bounded(payload)
        stream.seek(6)
        with patch.object(hashlib,"file_digest",None,create=True):
            self.assertEqual(a.h._stream_sha256(stream),hashlib.sha256(payload[6:]).hexdigest())
