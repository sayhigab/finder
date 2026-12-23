"""Opt-in spatial correspondence search, separate from global hash candidates.

SIFT features and reciprocal descriptor matches establish candidate shared
image regions, not confirmed duplicates. No global-hash prefilter is used.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from PIL import Image
import numpy as np

ALGORITHM = "sift_homography_v1"
MAX_SAMPLES = 2000
MAX_PAIRS = 100_000
MAX_MATCHES = 100_000
MAX_PIXELS = 40_000_000
LONG_EDGE = 640
KEYPOINT_LIMIT = 256
RATIO = .75
MIN_INLIERS = 8
MIN_INLIER_FRACTION = .5
MIN_COVERAGE = .01
REPROJECTION_PIXELS = 3.0
GEOMETRY_FIELDS = ("mutual_matches","inliers","inlier_fraction","first_coverage","second_coverage")


def _opencv():
    try:
        import cv2
    except ImportError:
        raise RuntimeError("Install Finder's geometry extra: pip install -e '.[geometry]'") from None
    if not hasattr(cv2, "SIFT_create"):
        raise RuntimeError("Installed OpenCV does not support SIFT")
    return cv2


@dataclass(frozen=True)
class Features:
    points: np.ndarray
    descriptors: np.ndarray | None
    size: tuple[int,int]


def features(path, cv2, detector):
    with Image.open(path) as im:
        if im.width*im.height>MAX_PIXELS:
            raise ValueError("Geometry scan image exceeds 40 million pixels")
        gray=im.convert("L")
        gray.thumbnail((LONG_EDGE,LONG_EDGE),Image.Resampling.LANCZOS)
        size=gray.size
        if min(size)<16:
            return Features(np.empty((0,2),dtype=np.float32),None,size)
        keypoints, descriptors=detector.detectAndCompute(np.asarray(gray),None)
    if descriptors is None or len(keypoints)<2:
        return Features(np.empty((0,2),dtype=np.float32),None,size)
    # OpenCV may retain ties beyond nfeatures. Enforce the actual cap.
    order=sorted(range(len(keypoints)),key=lambda i:(-keypoints[i].response,
                    *keypoints[i].pt,keypoints[i].size,keypoints[i].angle,i))[:KEYPOINT_LIMIT]
    return Features(np.array([keypoints[i].pt for i in order],dtype=np.float32),
                    np.ascontiguousarray(descriptors[order],dtype=np.float32),size)


def _ratio_matches(matcher, left, right):
    result={}
    for pair in matcher.knnMatch(left,right,k=2):
        if len(pair)==2 and pair[0].distance<RATIO*pair[1].distance:
            result[pair[0].queryIdx]=pair[0].trainIdx
    return result


def _coverage(cv2, points, size):
    return float(cv2.contourArea(cv2.convexHull(points)))/(size[0]*size[1])


def match_features(a,b,cv2,matcher):
    if a.descriptors is None or b.descriptors is None:
        return None
    forward=_ratio_matches(matcher,a.descriptors,b.descriptors)
    if len(forward)<MIN_INLIERS:
        return None
    backward=_ratio_matches(matcher,b.descriptors,a.descriptors)
    pairs=[]
    left_seen,right_seen=set(),set()
    # Multiple orientation descriptors can share a spatial point. Do not
    # count those as independent correspondences.
    for i,j in sorted(forward.items()):
        if backward.get(j)!=i:
            continue
        l,r=tuple(np.round(a.points[i],1)),tuple(np.round(b.points[j],1))
        if l in left_seen or r in right_seen:
            continue
        left_seen.add(l); right_seen.add(r); pairs.append((i,j))
    if len(pairs)<MIN_INLIERS:
        return None
    left=np.array([a.points[i] for i,j in pairs],dtype=np.float32)
    right=np.array([b.points[j] for i,j in pairs],dtype=np.float32)
    transform, mask=cv2.findHomography(left,right,cv2.RANSAC,REPROJECTION_PIXELS,
                                      maxIters=1000,confidence=.99)
    if transform is None or mask is None or not np.isfinite(transform).all() or np.linalg.matrix_rank(transform)!=3:
        return None
    selected=mask.ravel().astype(bool)
    count=int(selected.sum())
    fraction=count/len(pairs)
    if count<MIN_INLIERS or fraction<MIN_INLIER_FRACTION:
        return None
    cov_a,cov_b=_coverage(cv2,left[selected],a.size),_coverage(cv2,right[selected],b.size)
    if min(cov_a,cov_b)<MIN_COVERAGE:
        return None
    return {"mutual_matches":len(pairs),"inliers":count,"inlier_fraction":fraction,
            "first_coverage":cov_a,"second_coverage":cov_b}


def geometric_candidates(samples, *, max_pairs=10_000, max_matches=1000):
    """Enumerate cross-split pairs under explicit CPU/memory/output limits."""
    samples=list(samples)
    if len(samples)>MAX_SAMPLES:
        raise ValueError("Geometry scan is limited to 2,000 samples")
    if (type(max_pairs) is not int or not 1<=max_pairs<=MAX_PAIRS
            or type(max_matches) is not int or not 1<=max_matches<=MAX_MATCHES):
        raise ValueError("Geometry pair and candidate budgets must be 1 to 100,000")
    cv2=_opencv()
    previous_threads=cv2.getNumThreads()
    cv2.setNumThreads(1)
    try:
        detector=cv2.SIFT_create(nfeatures=KEYPOINT_LIMIT)
        matcher=cv2.BFMatcher(cv2.NORM_L2)
        representations=[features(s.path,cv2,detector) for s in samples]
        split_counts=Counter(s.split for s in samples)
        total=sum(a*b for a,b in combinations(split_counts.values(),2))
        processed=featureless=0
        candidates=[]
        reason=None
        for i,j in combinations(range(len(samples)),2):
            a,b=samples[i],samples[j]
            if a.split==b.split:
                continue
            if processed>=max_pairs:
                reason="pair_budget"; break
            fa,fb=representations[i],representations[j]
            if fa.descriptors is None or fb.descriptors is None:
                featureless+=1
                processed+=1
                continue
            result=match_features(fa,fb,cv2,matcher)
            if result is not None and len(candidates)>=max_matches:
                reason="match_budget"; break
            processed+=1
            if result is not None:
                candidates.append({"first_sample":i+1,"second_sample":j+1,
                                  "first_split":a.split,"second_split":b.split,**result})
        candidates.sort(key=lambda p:(-p["inliers"],-p["inlier_fraction"],
                                      p["first_sample"],p["second_sample"]))
        return {"algorithm":ALGORITHM,"opencv_version":cv2.__version__,
                "parameters":{"long_edge":LONG_EDGE,"keypoint_limit":KEYPOINT_LIMIT,
                    "ratio":RATIO,"min_inliers":MIN_INLIERS,"min_inlier_fraction":MIN_INLIER_FRACTION,
                    "minimum_coverage":MIN_COVERAGE,"reprojection_pixels":REPROJECTION_PIXELS},
                "max_pairs":max_pairs,"max_matches":max_matches,"total_cross_split_pairs":total,
                "processed_pairs":processed,"featureless_pairs":featureless,
                "search_complete":reason is None and processed==total,"stop_reason":reason,
                "images_without_descriptors":sum(f.descriptors is None for f in representations),
                "ranking":"inliers_then_fraction","candidate_count":len(candidates),
                "candidates":candidates,
                "limitations":["Shared planar regions are review candidates, not duplicate proof.",
                    "Static backgrounds, repeated structures and featureless images limit this method.",
                    "No global hash prefilter; incomplete runs do not rule out additional pairs."]}
    finally:
        cv2.setNumThreads(previous_threads)
