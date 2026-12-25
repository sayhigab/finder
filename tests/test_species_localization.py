import unittest
from pathlib import Path
import hashlib
import json

import numpy as np
from PIL import Image

from finder_audit.species_engine import BACKBONE_NAME, BACKBONE_SHA256, FEATURES, LABELS, SCHEMA, SpeciesHead
from finder_audit.species_localization import (
    SCHEMA as LOC_SCHEMA, GRID, SpatialHead, center_target, decode_box, iou,
    normalized_box, pixel_crop, predict, load_spatial,
)


def loc_fixture():
    return dict(schema=LOC_SCHEMA,backbone=BACKBONE_NAME,backbone_sha256=BACKBONE_SHA256,
                grid=GRID,status="unvalidated_training_only",threshold=None,
                mean=[0]*FEATURES,scale=[1]*FEATURES,coef=[1]+[0]*(FEATURES-1),intercept=0,
                box_mean=[0]*FEATURES,box_scale=[1]*FEATURES,box_coef=[[0]*FEATURES for _ in range(4)],
                box_intercept=[0,0,-1,-1])


def rank_fixture():
    return SpeciesHead(dict(schema=SCHEMA,backbone=BACKBONE_NAME,backbone_sha256=BACKBONE_SHA256,
                            status="unvalidated_training_only",threshold=None,labels=list(LABELS),
                            mean=[0]*FEATURES,scale=[1]*FEATURES,coef=[[0]*FEATURES for _ in LABELS],
                            intercept=[8,0,0,0,0,0]))


class LocalizationTests(unittest.TestCase):
    def test_exact_center_target_roundtrip(self):
        for box in ([0,0,1,1],[0,.05,.12,.7],[.99,.82,1,1],[.25,.25,.75,.75]):
            cell,target=center_target(box)
            np.testing.assert_allclose(decode_box(cell,target),box,atol=1e-12)
            self.assertAlmostEqual(iou(decode_box(cell,target),box),1.)

    def test_source_box_and_pixel_crop(self):
        rgb=Image.new("RGB",(200,100))
        rgb.paste((255,0,0),(40,10,81,41))
        b=normalized_box([40.5,10.2,40.,30.2],200,100)
        c=pixel_crop(rgb,b)
        self.assertEqual(c.size,(41,31))
        self.assertTrue(np.all(np.asarray(c)==[255,0,0]))
        self.assertEqual(iou([0,0,0.5,0.5],[0.5,0.5,1,1]),0.)
        for source in ([-1,0,5,5],[0,0,0,1],[0,0,201,20],[float("nan"),0,2,2]):
            with self.assertRaises(ValueError):
                normalized_box(source,200,100)

    def test_decode_bounds_and_invalid_input(self):
        for cell,offsets in [(0,[-1e5,-1e5,1e5,1e5]),(48,[1e5,1e5,-1e5,-1e5])]:
            box=decode_box(cell,offsets)
            self.assertTrue(np.all((box>=0)&(box<=1)))
            self.assertGreater(box[2]-box[0],0)
        for cell,offsets in [(-1,[0]*4),(49,[0]*4),(0,[0,0,0,float('nan')]),(0,[0]*3)]:
            with self.assertRaises(ValueError):
                decode_box(cell,offsets)

    def test_cell_is_learned_and_proposal_not_presence(self):
        grid=np.zeros((GRID*GRID,FEATURES))
        grid[34,0]=8
        r=SpatialHead(loc_fixture()).propose(grid)
        self.assertEqual(r["cell"],34)
        self.assertGreater(r["score"],.9)
        self.assertIn("not a presence probability",r["score_note"])
        self.assertEqual(SpatialHead(loc_fixture()).propose(np.zeros_like(grid))["cell"],0)

    def test_reject_bad_artifact_and_nonfinite_features(self):
        for changes in (dict(schema="wrong"),dict(grid=9),dict(threshold=.5),
                        dict(status="validated"),dict(box_scale=[0]*FEATURES),
                        dict(box_coef=[[float("inf")]*FEATURES]*4),
                        dict(intercept=float("nan"))):
            with self.assertRaises(ValueError):
                SpatialHead(dict(loc_fixture(),**changes))
        with self.assertRaises(ValueError):
            SpatialHead(loc_fixture()).propose(np.zeros((1,FEATURES)))
        grid=np.zeros((GRID*GRID,FEATURES)); grid[0,0]=float("nan")
        with self.assertRaises(ValueError):
            SpatialHead(loc_fixture()).propose(grid)

    def test_pipeline_uses_proposed_crop_and_abstains(self):
        seen=[]
        def pool(rgb):
            seen.append(rgb.size)
            return np.zeros(FEATURES)
        rgb=Image.new("RGB",(200,100))
        features=np.zeros((GRID*GRID,FEATURES)); features[24,0]=10
        r=predict(rgb,SpatialHead(loc_fixture()),rank_fixture(),lambda _:features,pool)
        self.assertEqual(r["status"],"abstain")
        self.assertIsNone(r["scientific_name"])
        self.assertEqual(r["candidates"][0]["scientific_name"],LABELS[0])
        self.assertLess(seen[0][0],200)
        self.assertLess(seen[0][1],100)
        wrong=rank_fixture();wrong.unvalidated=False
        with self.assertRaises(ValueError):
            predict(rgb,SpatialHead(loc_fixture()),wrong,lambda _:features,pool)

    def test_published_training_only_artifacts(self):
        root=Path(__file__).resolve().parents[1]/"experiments"
        metrics=json.loads((root/"SPECIES_ENGINE_LOCALIZATION_METRICS.json").read_text())
        for name,filename in (("localizer","LOCALIZER"),("full-head","FULL_HEAD"),("crop-head","CROP_HEAD")):
            p=root/f"SPECIES_ENGINE_LOCALIZATION_{filename}.json"
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),metrics[name+"_sha256"])
        self.assertEqual(metrics["validation_predictions"],0)
        self.assertEqual(metrics["test_predictions"],0)
        self.assertEqual(metrics["automatic_identifications"],0)
        self.assertIsNone(metrics["threshold"])
        self.assertTrue(metrics["in_sample_only"])
        self.assertEqual(metrics["in_sample_full"]["n"],metrics["in_sample_learned_crop"]["n"])
        head=load_spatial(root/"SPECIES_ENGINE_LOCALIZATION_LOCALIZER.json")
        self.assertIsInstance(head,SpatialHead)


if __name__=="__main__":
    unittest.main()
