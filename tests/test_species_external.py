import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from species_external_selection import KNOWN, UNKNOWN, QUOTAS, safe_path, rank, select
from species_external_media import SELECTED_SHA, excluded_endpoints
from species_external_evaluate import metrics,select_review
from finder_audit.species_engine import LABELS


class ExternalSpeciesTests(unittest.TestCase):
    def test_preregistered_selection_and_paths(self):
        p=Path(__file__).resolve().parents[1]/"experiments"/"SPECIES_ENGINE_EXTERNAL_SELECTION.json"
        d=json.loads(p.read_text())
        self.assertEqual(d["selection_sha256"],SELECTED_SHA)
        self.assertEqual(d["selected"],QUOTAS)
        self.assertEqual(d["events"],sum(QUOTAS.values()))
        self.assertTrue(safe_path("public/a/b.jpg"))
        for bad in ("../a.jpg","/a.jpg","a/../a.jpg","a//b.jpg","a\\b.jpg","a.jpg?x"):
            self.assertFalse(safe_path(bad))
        self.assertNotEqual(rank("frame","x"),rank("event","x"))
        with self.assertRaisesRegex(ValueError,"Taxonomy"):
            select({"categories":[]},[])

    def test_conservative_endpoints(self):
        w=[{"file_sha256":"a","pixel_sha256":"A"}]
        e=[{"file_sha256":"b","pixel_sha256":"A"},{"file_sha256":"c","pixel_sha256":"C"},
           {"file_sha256":"d","pixel_sha256":"D"},{"file_sha256":"d","pixel_sha256":"D"}]
        result={"search_complete":True,"candidates":[{"first_sample":1,"second_sample":3}]}
        exact,near=excluded_endpoints(w,e,[1,3,4,5],result,result)
        self.assertEqual(exact,[1,4,5])
        self.assertEqual(near,[3])
        with self.assertRaisesRegex(ValueError,"Incomplete"):
            excluded_endpoints(w,e,[1,3,4,5],dict(result,search_complete=False),result)

    def test_metrics_keep_all_six_outputs_and_negative_groups(self):
        rows=[{"category":k,"label":v,"location":"A"} for k,v in KNOWN.items()]
        rows.extend([{"category":k,"label":v,"location":"B"} for k,v in UNKNOWN.items()])
        rows.append({"category":"empty","label":"empty","location":"B"})
        p=np.full((len(rows),len(LABELS)),.01)
        for i,r in enumerate(rows):
            p[i,LABELS.index(r["label"]) if r["label"] in LABELS else 0]=.95
        d=metrics(rows,p)
        self.assertEqual(d["known_top1_correct"],4)
        self.assertEqual(d["known_top3_correct"],4)
        self.assertEqual(d["fixed_cut_diagnostics"]["0.95"]["unknown"]["accepted"],3)
        self.assertEqual(d["fixed_cut_diagnostics"]["0.95"]["empty"]["accepted"],1)
        self.assertEqual(d["uniform_random_top1"],1/6)
        p[0,0]=float("nan")
        with self.assertRaises(ValueError):
            metrics(rows,p)

    def test_published_external_result_is_bound_not_calibrated(self):
        root=Path(__file__).resolve().parents[1]/"experiments"
        screen=json.loads((root/"SPECIES_ENGINE_EXTERNAL_SCREEN.json").read_text())
        d=json.loads((root/"SPECIES_ENGINE_EXTERNAL_METRICS.json").read_text())
        from species_external_evaluate import HEAD_SHA
        self.assertEqual(screen["private_screen_sha256"],d["screen_sha256"])
        self.assertEqual(d["head_sha256"],HEAD_SHA)
        self.assertEqual(screen["cross_source_pairs"],240*155)
        self.assertEqual(sum(d["review_counts"].values()),155)
        self.assertEqual(sum(d["retained_support"].values()),68)
        self.assertEqual(d["known_top1_correct"],20)
        self.assertEqual(d["known_top3_correct"],29)
        self.assertEqual(d["known_n"],33)
        self.assertEqual(d["fixed_cut_diagnostics"]["0.95"]["empty"]["accepted"],7)
        self.assertIsNone(d["head_threshold"])
        self.assertEqual(d["status"],"external_ranking_evaluated_not_calibrated")

    def test_review_gate_stops_before_model_scores(self):
        rows=[{"category":"empty","label":"empty","location":"A"}]
        result={"search_complete":True,"candidates":[],"processed_samples":241,
                "total_cross_split_pairs":240,"processed_pairs":240}
        hashes=[{"file_sha256":str(i),"pixel_sha256":str(i)} for i in range(241)]
        screen={"selection_sha256":SELECTED_SHA,"external":[{"ordinal":1,"hashes":hashes[-1]}],
                "wcs_hashes":hashes[:-1],"dhash":result,"geometry":result,
                "exact_external_excluded":[],"near_external_excluded":[]}
        review={"selection_sha256":SELECTED_SHA,"completed_before_predictions":True,
                "photo_decisions":["visibly_empty"]}
        kept,d=select_review(rows,screen,review)
        self.assertEqual(kept,[1])
        self.assertFalse(d["gate_passed"])
        with self.assertRaisesRegex(ValueError,"availability"):
            select_review(rows,screen,dict(review,photo_decisions=["unavailable"]))
        with self.assertRaisesRegex(ValueError,"scope"):
            select_review(rows,dict(screen,geometry=dict(result,processed_pairs=1)),review)


if __name__=="__main__":
    unittest.main()
