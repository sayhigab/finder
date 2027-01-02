"""Synthetic ZIP member integrity and image validation, no network."""
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch
from types import SimpleNamespace
import zipfile
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_acquire as a


class AcquisitionTests(unittest.TestCase):
    def fixture(self):
        stream=io.BytesIO();Image.new("RGB",(16,12),(23,44,55)).save(stream,"PNG");raw=stream.getvalue()
        zipstream=io.BytesIO()
        with zipfile.ZipFile(zipstream,"w",compression=zipfile.ZIP_STORED) as z:z.writestr("fixture.png",raw)
        data=zipstream.getvalue()
        with zipfile.ZipFile(io.BytesIO(data)) as z:row=z.infolist()[0]
        return raw,data,row

    def test_valid_member_and_image(self):
        raw,data,row=self.fixture()
        self.assertEqual(a.member(row,lambda offset,size:data[offset:offset+size]),raw)
        self.assertEqual(len(a.check_image(raw,16,12)),64)

    def test_crc_changed_fails(self):
        _,data,row=self.fixture()
        def corrupt(offset,size):
            raw=bytearray(data[offset:offset+size])
            if offset:raw[-1]^=1
            return bytes(raw)
        with self.assertRaises(ValueError):a.member(row,corrupt)

    def test_dimensions_changed_fails(self):
        raw,_,_=self.fixture()
        with self.assertRaises(ValueError):a.check_image(raw,15,12)

    def test_range_limits_before_network(self):
        for start,size in ((-1,1),(0,0),(0,a.LIMIT+1),(a.meta.SIZE-1,2)):
            with self.assertRaises(ValueError):a.ranged(start,size)

    def test_segment_bounds_before_source_access(self):
        for start,stop in ((-1,2),(0,65),(1,1),(340,342)):
            with self.assertRaises(ValueError):a.run(Path("."),Path("missing"),Path("missing"),start,stop)

    def test_persistent_transport_same_strict_contract(self):
        class Response:
            status_code=206
            headers={"Content-Range":f"bytes 3-5/{a.meta.SIZE}","x-goog-generation":a.meta.GENERATION}
            raw=Mock()
            def __enter__(self):return self
            def __exit__(self,*args):pass
        response=Response();response.raw.read.return_value=b"abc"
        session=Mock();session.get.return_value=response
        with patch.dict(sys.modules,{"requests":SimpleNamespace(Session=lambda:session)}):
            with a.PersistentRangeReader() as reader:
                self.assertEqual(reader(3,3),b"abc")
                call=session.get.call_args
                self.assertFalse(call.kwargs["allow_redirects"])
                self.assertTrue(call.kwargs["stream"])
                self.assertEqual(call.kwargs["headers"]["Range"],"bytes=3-5")
                response.raw.read.assert_called_once_with(4,decode_content=False)
                response.status_code=200
                with self.assertRaises(ValueError):reader(3,3)
                response.status_code=206
                response.headers["x-goog-generation"]="wrong"
                with self.assertRaises(ValueError):reader(3,3)
            session.close.assert_called_once()
