import tempfile
from pathlib import Path
import unittest
from PIL import Image,ImageDraw,ImageOps
from experiments import diodon_development_review_preflight as r

class ReviewPrepTests(unittest.TestCase):
    def test_transform_copy_is_candidate(self):
        im=Image.new('RGB',(160,100),'white');d=ImageDraw.Draw(im);d.rectangle((20,20,90,80),fill='black');d.ellipse((105,20,135,50),fill='grey')
        a=r.fingerprints(im);b=r.fingerprints(ImageOps.mirror(im))
        dd,pd,trans=r.compare(a,b)
        self.assertEqual(dd,0);self.assertEqual(pd,0);self.assertTrue(trans)

    def test_invalid_private_plan_fails_before_any_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/'plan.private.json';f.write_bytes(b'{}');f.chmod(0o600)
            with self.assertRaises(ValueError):r.run(p,'0'*64,'0'*64,p)
            self.assertFalse((p/'review').exists())
