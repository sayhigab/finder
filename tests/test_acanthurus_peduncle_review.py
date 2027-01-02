import copy
import unittest
from PIL import Image
from experiments import acanthurus_peduncle_review as p


def fixture():
    rows=[]
    for i in range(14):
        sha=f'{i:064x}'
        rows.append({'sha256':sha,'component':i//2,'modality':'natural_underwater','size':[900,500],
                     'tags':{c:p.tag(c,sha) for c in p.CONDITIONS}})
    idx={'schema':'finder-peduncle-private-index-v1','rows':rows}
    obs={c:{r['tags'][c]:['visible','indeterminate'] for r in rows} for c in p.CONDITIONS}
    return idx,obs


class PeduncleTest(unittest.TestCase):
    def test_letterbox(self):
        im=Image.new('RGB',(400,200),(255,0,0));res=p.letterbox(im,224)
        self.assertEqual(res.size,(224,224));self.assertEqual(res.getpixel((0,0)),p.h.FILL)
        self.assertEqual(res.getpixel((0,56)),(255,0,0));self.assertEqual(res.getpixel((223,167)),(255,0,0));self.assertEqual(res.getpixel((223,168)),p.h.FILL)
        with self.assertRaises(ValueError):p.letterbox(im,336)

    def test_paired_transitions_and_components(self):
        idx,obs=fixture()
        for i in (0,1):obs['native'][idx['rows'][i]['tags']['native']]=['visible','resolved']
        r=p.aggregate(idx,obs)
        self.assertEqual(r['declared_components_total'],7)
        self.assertEqual(r['conditions']['native']['represented_declared_components_resolved'],1)
        self.assertEqual(r['conditions']['native']['peduncle_visible_but_spine_not_resolved'],12)
        self.assertEqual(r['paired_spine_transitions']['224_native']['indeterminate->resolved'],2)
        self.assertFalse(r['scientific_validation']);self.assertTrue(r['single_sequential_reader'])

    def test_illegal_resolved_without_region(self):
        idx,obs=fixture();obs['224'][idx['rows'][0]['tags']['224']]=['not_visible','resolved']
        with self.assertRaises(ValueError):p.aggregate(idx,obs)

    def test_missing_duplicate_or_unbound_row(self):
        idx,obs=fixture();del obs['224'][idx['rows'][0]['tags']['224']]
        with self.assertRaises(ValueError):p.aggregate(idx,obs)
        idx,obs=fixture();idx['rows'][1]=copy.deepcopy(idx['rows'][0])
        with self.assertRaises(ValueError):p.aggregate(idx,obs)
        idx,obs=fixture();idx['rows'][0]['tags']['native']='unbound'
        with self.assertRaises(ValueError):p.aggregate(idx,obs)

if __name__=='__main__':unittest.main()
