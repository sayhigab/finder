import sys
from pathlib import Path
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).parents[1]/'experiments'))
import coralscapes_megafish_validation as v
sys.path.pop(0)

class CoralscapesDetectorTests(unittest.TestCase):
    def test_encoding_and_half_open_reference(self):
        x=np.zeros((20,30),dtype=np.uint16); x[2:5,3:7]=50001;x[7,9]=50002;x[19,29]=25
        ref,sem=v.references(x,1)
        self.assertEqual(ref,{50001:((3,2,7,5),'small'),50002:((9,7,10,8),'small')})
        self.assertEqual(sem,1)
        x[0,1]=800;self.assertRaises(ValueError,v.references,x)
        self.assertRaises(ValueError,v.references,x.astype(np.uint8))
    def test_one_to_one_not_double_counted(self):
        ref={50001:((0,0,10,10),'small'),50002:((1,1,11,11),'small')}
        det=[(.9,0,(0,0,10,10)),(.8,1,(0,0,10,10)),(.7,2,(0,0,10,10))]
        d=v.describe(det,ref,0)
        self.assertEqual(d['matched_instances'],2);self.assertEqual(d['unmatched_boxes'],1);self.assertEqual(d['matched_small'],2)
        self.assertEqual(v.match(det[:1],ref),{50001})
    def test_ambiguous_presence_not_negative(self):
        d=v.describe([(.8,0,(0,0,10,10))],{},1)
        self.assertEqual(d['ambiguous_noninstance_images'],1);self.assertEqual(d['zero_fish_annotation_images'],0)
        d=v.describe([],{},0);self.assertEqual(d['zero_fish_annotation_images'],1);self.assertEqual(d['zero_fish_annotation_detected'],0)
    def test_size_bins_and_no_detection(self):
        a=np.zeros((400,400),dtype=np.uint16);a[:32,:32]=50000;a[50:146,50:146]=50001
        r,sem=v.references(a,1);self.assertEqual([r[i][1] for i in sorted(r)],['medium','large'])
        d=v.describe([],r,sem);self.assertEqual(d['positive_images'],1);self.assertEqual(d['positive_detected'],0);self.assertEqual(d['unmatched_instances'],2)
