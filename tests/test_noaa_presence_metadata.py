"""Metadata-only fixtures; no source downloads or image data."""
import hashlib
import sys
from pathlib import Path
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_metadata as m
import noaa_presence_select as s


class MetadataTests(unittest.TestCase):
    def test_pinned_bytes(self):
        self.assertEqual(m.check(b"x",1,hashlib.sha256(b"x").hexdigest()),b"x")
        with self.assertRaises(ValueError):m.check(b"y",1,hashlib.sha256(b"x").hexdigest())

    def test_metadata_ranges_no_media(self):
        f=m.MetadataFile(100,b"abc",70,b"xyz")
        f.seek(70);self.assertEqual(f.read(3),b"abc")
        f.seek(-3,2);self.assertEqual(f.read(),b"xyz")
        f.seek(0)
        with self.assertRaises(ValueError):f.read(1)

    def test_group_proxy_includes_stratum(self):
        im={"location":"anonymous","file_name":"recording_123_456.jpg","habitat_type":"eelgrass",
            "filter":True,"visibility":"low"}
        self.assertEqual(m.group(im),("anonymous","recording","eelgrass",True,"low"))

    def test_deterministic_order_domain(self):
        self.assertEqual(s.order("image",12),s.order("image",12))
        self.assertNotEqual(s.order("image",12),s.order("group",12))
        self.assertEqual(s.canon({"b":1,"a":0}),b'{"a":0,"b":1}')
