import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"experiments"))
from species_localization_costa import (PIN, EXPECTED, TARGETS, PINS, rank, within_exclusions,
                                        score_metrics, hash_image)
from finder_audit.species_engine import LABELS


class CostaProtocolTests(unittest.TestCase):
    def test_published_selection_and_head_pins(self):
        data=json.loads((ROOT/"experiments/SPECIES_ENGINE_LOCALIZATION_COSTA_SELECTION.json").read_text())
        self.assertEqual(data["selection_sha256"],PIN)
        self.assertEqual(data["source_label_counts"],EXPECTED)
        self.assertEqual(data["selected"],{v[0]:v[1] for v in TARGETS.values()})
        metrics=json.loads((ROOT/"experiments/SPECIES_ENGINE_LOCALIZATION_METRICS.json").read_text())
        self.assertEqual(PINS,{"localizer":metrics["localizer_sha256"],
                               "full_head":metrics["full-head_sha256"],"crop_head":metrics["crop-head_sha256"]})
        self.assertEqual(rank("Pizote",1,7),rank("Pizote",1,7))
        self.assertNotEqual(rank("Pizote",1,7),rank("Pizote",1,8))

    def test_unknown_never_counted_correct_and_paired_support(self):
        rows=[{"label":LABELS[0]},{"label":"nasua narica"},{"label":"didelphis marsupialis"}]
        full=[np.array([.6,.08,.08,.08,.08,.08]),np.array([.01,.01,.01,.01,.95,.01]),np.ones(6)/6]
        crop=[np.array([.08,.08,.08,.6,.08,.08]),full[1],full[2]]
        r=score_metrics(rows,full,crop)
        self.assertEqual(r["full"][LABELS[0]]["top1"],1)
        self.assertEqual(r["crop"][LABELS[0]]["top1"],0)
        self.assertNotIn("top1",r["crop"]["nasua narica"])
        self.assertEqual(r["crop"]["nasua narica"]["ranked_first"],{"nasua nasua":1})
        self.assertEqual(r["crop"]["nasua narica"]["score_at_least"]["0.95"],1)
        self.assertEqual(r["paired_known_top1"],{"full_correct/crop_wrong":1})
        self.assertEqual(score_metrics([],[],[])["full"][LABELS[0]],{"n":0})

    def test_within_screen_excludes_both_repeat_endpoints(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp); a,b,c=(p/f"{i}.png" for i in range(3))
            rgb=Image.fromarray(np.tile(np.arange(32,dtype=np.uint8),(32,1))*8)
            rgb.save(a);rgb.save(b)
            rgb.transpose(Image.Transpose.FLIP_LEFT_RIGHT).save(c)
            hashes=[hash_image(f) for f in (a,b,c)]
            exact,near,pairs=within_exclusions(hashes,[9,20,35],[a,b,c])
            self.assertEqual(exact,{9,20})
            self.assertEqual(near,{9,20})
            self.assertEqual(pairs,1)


if __name__=="__main__":
    unittest.main()
