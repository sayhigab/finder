import sys
from pathlib import Path
import unittest
import numpy as np

sys.path.insert(0,str(Path(__file__).parents[1]/"experiments"))
import afsc_megafish_retrospective as a
import acanthurus_megafish_focal_dev as b
sys.path.pop(0)


def head():
    arr=np.zeros((1,25200,6),dtype=np.float32)
    arr[0,:,2:4]=1
    return arr


class TestMegaFishRetrospective(unittest.TestCase):
    def test_geometry_odd_pad(self):
        scale,nw,nh,x,y=a.geometry(1280,721)
        self.assertEqual((scale,nw,nh,x,y),(.5,640,361,0,139))

    def test_confidence_product_and_padding(self):
        arr=head()
        arr[0,0]=[320,320,100,100,.6,.5]
        arr[0,1]=[320,320,100,100,.5,.5]
        arr[0,2]=[320,20,20,20,.9,.9]
        arr[0,3]=[320,300,10,10,.6,.2]
        score,kept,padding=a.postprocess(arr,(1280,720,.5,0,140))
        self.assertAlmostEqual(score,.81,places=5)
        self.assertEqual(len(kept),1)
        self.assertAlmostEqual(kept[0][0],.3,places=5)
        self.assertEqual(padding,1)

    def test_invalid_head_blocks(self):
        arr=head()
        arr[0,2,4]=1.1
        with self.assertRaisesRegex(ValueError,"Invalid"):
            a.postprocess(arr,(640,640,1,0,0))

    def test_metrics_and_localization(self):
        self.assertEqual(a.metrics([1,0,1,0],[True,True,False,False])["balanced_accuracy"],.5)
        d=a.localization([(.7,0,(10,10,30,30))],[(10,10,20,20)])
        self.assertTrue(d["top_center"]);self.assertTrue(d["any_iou50"])
        self.assertFalse(a.localization([],[(0,0,5,5)])["any_iou50"])

    def test_focal_tiles_have_overlap_and_dedup(self):
        self.assertEqual(b.tile_rectangles(100,100),[(0,0,60,60),(40,0,100,60),(0,40,60,100),(40,40,100,100)])
        k=b.merge_detections([[ (.3,0,(20,20,50,50)) ],[(.8,1,(20,20,50,50))]])
        self.assertEqual(len(k),1);self.assertEqual(k[0][0],.8)
        self.assertEqual(b.describe(k,(20,20,50,50))["top_iou50"],1)
        self.assertEqual(b.describe([],(20,20,50,50))["detected"],0)
