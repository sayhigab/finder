import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'experiments'))
import acanthurus_pre2024_multiview_intake as i
sys.path.pop(0)

class NewByteIntakeTests(unittest.TestCase):
    def row(self,modality,focal,pose):
        group={'observation_id':123,'species':'bahianus'}
        view={'token':'v1','original_url':'https://inaturalist-open-data.s3.amazonaws.com/photos/987/original.jpg','source_attribution':'(c) Example, some rights reserved (CC BY)'}
        media={'file':'v1.jpg','sha256':'b'*64,'bytes':100}
        review={'modality':modality,'focal':focal,'pose':pose,**{f:0 for f in i.multi.FLAGS}}
        return i.make_row(group,view,media,review)
    def test_unknown_environment_remains_unknown(self):
        a=self.row('surface_uncertain','yes','lateral')
        self.assertEqual(a['modality'],'unknown');self.assertIsNone(a['capture_group']);self.assertIsNone(a['voucher']);self.assertEqual(a['taxon']['basis'],'community_label')
        self.assertEqual(a['source_event'],a['source_page']);self.assertEqual(len(a['reviews']),1)
    def test_school_context_does_not_get_focal_modality(self):
        self.assertEqual(self.row('underwater','no','unknown')['modality'],'natural_underwater_school_context')
        self.assertEqual(self.row('underwater','yes','lateral')['modality'],'natural_underwater')
        self.assertEqual(self.row('underwater','yes','other')['modality'],'unknown')
