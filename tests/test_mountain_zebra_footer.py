import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from mountain_zebra_footer_evaluate import border_mask, compare, fit_original, matrix_digest
from mountain_zebra_pilot_evaluate import fit_compare


class FooterTests(unittest.TestCase):
    def test_equal_area_unchanged_original(self):
        data=np.full((41,13,3),255,dtype=np.uint8)
        data[0,0]=0
        im=Image.fromarray(data)
        top,a=border_mask(im,"top")
        bottom,b=border_mask(im,"bottom")
        self.assertEqual(a["masked_pixels"],26)
        self.assertEqual(a["masked_pixels"],b["masked_pixels"])
        self.assertEqual((a["changed_pixels"],b["changed_pixels"]),(25,26))
        np.testing.assert_array_equal(np.asarray(im),data)
        np.testing.assert_array_equal(np.asarray(top)[2:],data[2:])
        np.testing.assert_array_equal(np.asarray(bottom)[:-2],data[:-2])
        self.assertTrue((np.asarray(top)[:2]==0).all())
        self.assertTrue((np.asarray(bottom)[-2:]==0).all())

    def test_small_and_invalid(self):
        im=Image.new("RGB",(3,2))
        self.assertEqual(border_mask(im,"top")[1]["masked_pixels"],3)
        self.assertEqual(border_mask(im,"bottom")[1]["changed_pixels"],0)
        for image,side in ((Image.new("RGB",(3,1)),"top"),(Image.new("L",(3,4)),"bottom"),(im,"left")):
            with self.assertRaises(ValueError):border_mask(image,side)

    def test_original_matrix_gate(self):
        events=[]
        for s,(shared,changes,n_test) in enumerate(((17,3,83),(20,0,6),(20,0,44),(18,2,45)),1):
            for role,n in (("shared",shared),("far_only",changes),("near_only",changes),("test",n_test)):
                for _ in range(n):
                    events.append(dict(event=str(len(events)),stratum=s,role=role,label_ordinal=1+(s-1)%2))
        x=np.array([[e["label_ordinal"],e["stratum"]/10] for e in events],dtype=float)
        prior={**fit_compare(x,events),"feature_dimension":2,"feature_digest_sha256":matrix_digest(x)}
        models,original,test,targets=fit_original(x,events,prior)
        self.assertEqual(len(models),2)
        self.assertEqual(compare(events,test,targets,*original)["both_correct"],178)
        x[test,0]+=1
        with self.assertRaisesRegex(ValueError,"digest"):
            fit_original(x,events,prior)
