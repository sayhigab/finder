import unittest
import numpy as np
try:
    import cv2
except ImportError:
    cv2=None
if cv2 is not None:
    from experiments.ditria_sam2_independent_masks import selection,compare,summarize,overlap,METHODS


@unittest.skipIf(cv2 is None,"OpenCV optional")
class DitriaTests(unittest.TestCase):
    def test_split_exclusion_and_empty_stratum(self):
        data={"images":[{"id":i,"file_name":f"{i}.jpg"} for i in range(1,5)],
              "annotations":[{"image_id":i,"bbox":[1,1,5,5],"iscrowd":0} for i in range(1,5)]}
        meta={"1.jpg":{"deployment":"g1","suggested_use":"train"},"2.jpg":{"deployment":"g1","suggested_use":"test"},
              "3.jpg":{"deployment":"g2","suggested_use":"test"},"4.jpg":{"deployment":"g3","suggested_use":"novel_test"}}
        selected,groups,_=selection(data,meta)
        self.assertEqual([x["file_name"] for x in selected],["3.jpg",None,"4.jpg",None])
        self.assertEqual(groups["g1"],{"train","test"})

    def test_overlap_edge_not_overlap(self):
        self.assertFalse(overlap({"bbox":[0,0,5,5]},{"bbox":[5,0,5,5]}))
        self.assertTrue(overlap({"bbox":[0,0,5,5]},{"bbox":[4,0,5,5]}))

    def test_group_macro_distinct_from_appearance(self):
        a={"bbox":[0,0,4,4],"area":16,"segmentation":[[0,0,4,0,4,4,0,4]]}
        pos=np.zeros((1,10,10),bool);pos[0,0:5,0:5]=True
        yes=compare([a],pos,10,10)[0][0]
        no=compare([a],np.zeros_like(pos),10,10)[0][0]
        out=summarize([("A",yes)]*10+[("B",no)])
        self.assertEqual(out["methods"]["S_sam2_box"]["retention"],.5)
        self.assertEqual(out["methods"]["S_sam2_box"]["qualifies_appearances"],10)
        self.assertEqual(out["deployments"],2)

    def test_mask_outside_box_scored(self):
        a={"bbox":[1,1,4,4],"area":16,"segmentation":[[1,1,5,1,5,5,1,5]]}
        b={"bbox":[7,7,4,4],"area":16,"segmentation":[[7,7,11,7,11,11,7,11]]}
        pred=np.zeros((2,13,13),bool);pred[0,1:6,1:6]=True;pred[0,7:12,7:12]=True
        pred[1,7:12,7:12]=True
        out=compare([a,b],pred,13,13)
        self.assertEqual(out[0][0]["S_sam2_box"]["rival_exclusive_fraction"],.5)
        self.assertEqual(out[0][0]["A_box"]["rival_exclusive_fraction"],0.)

    def test_reject_bad_shape(self):
        with self.assertRaises(ValueError):
            compare([],np.zeros((1,3,3),bool),3,3)

if __name__=="__main__":
    unittest.main()
