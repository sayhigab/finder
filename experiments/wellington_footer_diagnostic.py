"""Exploratory post-outcome diagnostic on the existing fixed review selection.

This does not reclassify pairs, change the detector or publish coordinates.
"""
import argparse
import json
from pathlib import Path
from collections import defaultdict

from finder_audit.geometric_duplicates import _opencv, features, match_features, KEYPOINT_LIMIT
from wellington_geometry import TRANSFORMS


class Trace:
    def __init__(self,cv2):
        self.cv2=cv2
    def __getattr__(self,key):
        return getattr(self.cv2,key)
    def findHomography(self,left,right,*args,**kwargs):
        result=self.cv2.findHomography(left,right,*args,**kwargs)
        if result[1] is None:
            raise ValueError("Candidate could not be reproduced")
        mask=result[1].ravel().astype(bool)
        self.points=left[mask],right[mask]
        return result


def diagnose(work):
    cv2=_opencv()
    previous=cv2.getNumThreads()
    cv2.setNumThreads(1)
    try:
        detector=cv2.SIFT_create(nfeatures=KEYPOINT_LIMIT)
        matcher=cv2.BFMatcher(cv2.NORM_L2)
        summary=defaultdict(lambda:{"pairs":0,"majority_in_bottom_decile_both":0,
                                    "inliers":0,"inliers_bottom_decile_both":0})
        for row in json.loads((work/"review_selection.json").read_text()):
            i,j=row["first_sample"],row["second_sample"]
            if not 1<=i<=48 or not 49<=j<=240:
                raise ValueError("Unexpected pair ordinal")
            k,v=divmod(j-49,4); name=TRANSFORMS[v]
            ext=".jpg" if name in {"half_jpeg25","crop50_rotate25_half_jpeg40"} else ".png"
            a=features(work/f"source-{i:03d}.jpg",cv2,detector)
            b=features(work/f"query-{k+1:03d}-{name}{ext}",cv2,detector)
            trace=Trace(cv2)
            result=match_features(a,b,trace,matcher)
            if result is None:
                raise ValueError("Candidate could not be reproduced")
            left,right=trace.points
            bottom=int(((left[:,1]>=.9*a.size[1])&(right[:,1]>=.9*b.size[1])).sum())
            stats=summary[row["scope"]]
            stats["pairs"]+=1
            stats["inliers"]+=len(left)
            stats["inliers_bottom_decile_both"]+=bottom
            stats["majority_in_bottom_decile_both"]+=bottom*2>len(left)
        return dict(summary)
    finally:
        cv2.setNumThreads(previous)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--work",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(diagnose(args.work),f,indent=2); f.write("\n")
