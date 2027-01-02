import base64
import hashlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from PIL import Image

sys.path.insert(0,str(Path(__file__).parents[1]/"experiments"))
import afsc_trawl_stress_acquire as afsc


class AcquisitionTests(unittest.TestCase):
    def test_source_check_fails_changed_bytes_or_dimensions(self):
        im=Image.new("RGB",(20,10))
        out=io.BytesIO();im.save(out,"PNG");data=out.getvalue()
        pin={"bytes":len(data),"md5":base64.b64encode(hashlib.md5(data).digest()).decode()}
        row={"width":20,"height":10}
        self.assertEqual(afsc.check(data,row,pin),hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(ValueError,"bytes"):afsc.check(data+b"x",row,pin)
        with self.assertRaisesRegex(ValueError,"shape"):afsc.check(data,{"width":21,"height":10},pin)

    def test_any_cross_video_candidate_withholds_both_complete_pairs(self):
        rows=[{"ordinal":i,"group":["2025",str(i//4),str(i//2),"clip"+str(i//2)],"label":i%2}
              for i in range(6)]
        stored=[{"sha256":str(i)} for i in range(6)]
        with patch.object(afsc,"hash_candidate", lambda a,b:set((a,b))=={0,3}):
            remaining,aggregate=afsc.conflict_screen(rows,stored,list(range(6)))
        self.assertEqual(remaining,[4,5])
        self.assertEqual(aggregate["pairs_withheld"],2)
        self.assertEqual(aggregate["remaining_tow_proxies"],1)

    def test_exact_duplicate_within_video_withholds_pair(self):
        rows=[{"ordinal":i,"group":["2025","1","1","clip"],"label":i} for i in range(2)]
        with patch.object(afsc,"hash_candidate",lambda a,b:False):
            remaining,aggregate=afsc.conflict_screen(rows,[{"sha256":"same"}]*2,[0,1])
        self.assertEqual(remaining,[])
        self.assertEqual(aggregate["pair_counts"]["exact_pairs"],1)
