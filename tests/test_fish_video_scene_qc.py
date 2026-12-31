"""Synthetic-only checks of bounded video grouping and candidate counts."""
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC=importlib.util.spec_from_file_location("fish_video_scene_qc",
    Path(__file__).resolve().parents[1]/"experiments"/"fish_video_scene_qc.py")
study=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


def row(i,clip,t,digest=None):
    return {"clip_index":clip,"seconds":t,"file":f"frame-{i}.png",
            "sha256":digest or f"{i:064x}","bytes":10}


class VideoSceneQCTest(unittest.TestCase):
    def test_manifest_permits_exact_copies_but_rejects_repeated_sample_keys(self):
        a,b=row(1,1,0),row(2,2,0)
        b["sha256"]=a["sha256"]
        self.assertEqual(study.frame_rows(json.dumps([a,b])),[a,b])
        for bad in ([a,a],[a,row(2,1,0)],[a,row(2,1,1)],
                    [a,{**b,"bytes":True}],[a,{**b,"file":"../escape.png"}],
                    [a,{**b,"extra":"label"}]):
            with self.assertRaises((study.h.NasoFieldError,ValueError)):
                study.frame_rows(json.dumps(bad))

    def test_pair_counts_distinguish_same_clip_and_cross_clip(self):
        a,b,c=row(1,1,0),row(2,1,1),row(3,2,0)
        c["sha256"]=b["sha256"]
        reps=[(a,"a","ma"),(b,"b","mb"),(c,"c","mc")]
        stats={"statistics":{"inliers":10},"both_region_inliers":10}
        with patch.object(study.g,"match_support_regions",side_effect=[stats,stats,None]), \
             patch.object(study.g,"match_features",side_effect=[{"inliers":10},None,{"inliers":8}]):
            aggregate,private=study.pair_comparison(reps,SimpleNamespace(__version__="test"),
                object(),[(0,.8,1,1)])
        self.assertEqual(aggregate["pairs"]["same_clip"],
                         {"pairs":1,"exact_bytes":0,"raw":1,"masked":1})
        self.assertEqual(aggregate["pairs"]["cross_clip"],
                         {"pairs":2,"exact_bytes":1,"raw":1,"masked":1})
        self.assertEqual(aggregate["cross_clip_raw_only"],1)
        self.assertEqual(aggregate["cross_clip_masked_only"],1)
        self.assertEqual(aggregate["cross_clip_raw_all_inliers_in_both_regions"],1)
        self.assertEqual(aggregate["cross_clip_distinct_pairs_raw"],1)
        self.assertEqual(aggregate["cross_clip_distinct_pairs_masked"],1)
        self.assertEqual(len(private),2)
        self.assertFalse(aggregate["group_independence_certified"])
        self.assertNotIn("frame-1",json.dumps(aggregate))


if __name__=="__main__":
    unittest.main()
