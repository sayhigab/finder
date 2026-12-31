import io
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from experiments import bold_controlled_crossbank as b

class TestBoldCrossbank(unittest.TestCase):
    def test_exact_copy_hash_candidate_in_both_screens(self):
        image=Image.new('RGB',(32,32),'white')
        for x in range(10):
            for y in range(20):image.putpixel((x,y),(10,40,80))
        stream=io.BytesIO();image.save(stream,format='PNG')
        f=b.fingerprint(stream.getvalue());out=b.combine([f],[f])
        self.assertEqual(out['whole_mirror_candidates'],1)
        self.assertEqual(out['transformed_candidates'],1)
        self.assertEqual(out['dhash_min'],0);self.assertEqual(out['phash_min'],0)

    def test_empty_or_wrong_archives_fail_closed(self):
        with self.assertRaises(ValueError):b.combine([],[])
        with tempfile.TemporaryDirectory() as root:
            path=Path(root);(path/next(iter(b.ARCHIVES))).write_bytes(b'not a private archive')
            with self.assertRaises(ValueError):b.run(path)
