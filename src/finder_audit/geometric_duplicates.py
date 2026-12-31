"""Opt-in spatial correspondence search, separate from global hash candidates.

SIFT features and reciprocal descriptor matches establish candidate shared
image regions, not confirmed duplicates. No global-hash prefilter is used.
"""
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
import math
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
MAX_REGIONS = 4
MAX_REGION_AREA = .5
SUPPORT_RADIUS_FACTOR = 8.0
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
    excluded_fraction: float = 0.0
    boundary_keypoints_rejected: int = 0


def normalize_regions(regions):
    """Validate explicit normalized rectangles in the unrotated raster."""
    regions=list(regions)
    if len(regions)>MAX_REGIONS:
        raise ValueError("At most four geometry exclusion rectangles are supported")
    result=[]
    for rectangle in regions:
        if not isinstance(rectangle,(tuple,list)) or len(rectangle)!=4:
            raise ValueError("Each exclusion needs x0,y0,x1,y1")
        if any(type(v) not in (int,float) or not math.isfinite(v) for v in rectangle):
            raise ValueError("Geometry exclusion coordinates must be finite numbers")
        x0,y0,x1,y1=map(float,rectangle)
        if not (0<=x0<x1<=1 and 0<=y0<y1<=1):
            raise ValueError("Geometry exclusion needs ordered normalized coordinates in [0,1]")
        result.append((x0,y0,x1,y1))
    # Conservative additive cap: overlapping regions count separately.
    if sum((x1-x0)*(y1-y0) for x0,y0,x1,y1 in result)>MAX_REGION_AREA+1e-12:
        raise ValueError("Total declared exclusion rectangle area exceeds half the image")
    return tuple(result)


def _raster_regions(regions,size):
    w,h=size
    return [(math.floor(x0*w),math.floor(y0*h),math.ceil(x1*w),math.ceil(y1*h))
            for x0,y0,x1,y1 in regions]


def _safe_keypoint(keypoint,rectangles):
    x,y=keypoint.pt
    radius=SUPPORT_RADIUS_FACTOR*keypoint.size+2
    # Conservative circular support around the descriptor center; not a
    # mathematical guarantee for a multi-scale Gaussian pyramid.
    for x0,y0,x1,y1 in rectangles:
        dx=max(x0-x,0,x-x1)
        dy=max(y0-y,0,y-y1)
        if math.hypot(dx,dy)<=radius:
            return False
    return True


def features(path, cv2, detector, regions=()):
    with Image.open(path) as im:
        if im.width*im.height>MAX_PIXELS:
            raise ValueError("Geometry scan image exceeds 40 million pixels")
        gray=im.convert("L")
        # Remove excluded raw intensities before resampling. Do not modify
        # the original image, manifest, or exact-pixel analysis.
        for bounds in _raster_regions(regions,gray.size):
            gray.paste(127,bounds)
        gray.thumbnail((LONG_EDGE,LONG_EDGE),Image.Resampling.LANCZOS)
        size=gray.size
        rectangles=_raster_regions(regions,size)
        mask=None
        fraction=0.0
        if rectangles:
            mask=np.full((size[1],size[0]),255,dtype=np.uint8)
            for x0,y0,x1,y1 in rectangles:
                gray.paste(127,(x0,y0,x1,y1))
                mask[y0:y1,x0:x1]=0
            fraction=float(np.count_nonzero(mask==0)/mask.size)
        if min(size)<16:
            return Features(np.empty((0,2),dtype=np.float32),None,size,fraction)
        keypoints, descriptors=detector.detectAndCompute(np.asarray(gray),mask)
    if descriptors is None or len(keypoints)<2:
        return Features(np.empty((0,2),dtype=np.float32),None,size,fraction)
    # Masking the keypoint center alone can admit descriptors containing
    # synthetic mask edges. Discard nearby support conservatively too.
    allowed=[i for i,k in enumerate(keypoints) if _safe_keypoint(k,rectangles)]
    rejected=len(keypoints)-len(allowed)
    if len(allowed)<2:
        return Features(np.empty((0,2),dtype=np.float32),None,size,fraction,rejected)
    order=sorted(allowed,key=lambda i:(-keypoints[i].response,
                    *keypoints[i].pt,keypoints[i].size,keypoints[i].angle,i))[:KEYPOINT_LIMIT]
    return Features(np.array([keypoints[i].pt for i in order],dtype=np.float32),
                    np.ascontiguousarray(descriptors[order],dtype=np.float32),size,fraction,rejected)


def _ratio_matches(matcher, left, right):
    result={}
    for pair in matcher.knnMatch(left,right,k=2):
        if len(pair)==2 and pair[0].distance<RATIO*pair[1].distance:
            result[pair[0].queryIdx]=pair[0].trainIdx
    return result


def _coverage(cv2, points, size):
    return float(cv2.contourArea(cv2.convexHull(points)))/(size[0]*size[1])


def _match_features_support(a,b,cv2,matcher):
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
    stats={"mutual_matches":len(pairs),"inliers":count,"inlier_fraction":fraction,
           "first_coverage":cov_a,"second_coverage":cov_b}
    return stats,left[selected],right[selected]


def match_features(a,b,cv2,matcher):
    result=_match_features_support(a,b,cv2,matcher)
    return None if result is None else result[0]


def match_support_regions(a,b,cv2,matcher,*,first_regions=(),second_regions=()):
    """Count candidate inlier centers in declared regions; no coordinates exported.

    This is a separate diagnostic of an unmasked (or explicitly prepared)
    feature pair, not a change to candidate criteria or automatic rejection.
    A shared caption can explain a geometric candidate without proving that
    the depicted subjects match. Empty regions count zero; overlapping
    rectangles never count a point twice.
    """
    first=normalize_regions(first_regions)
    second=normalize_regions(second_regions)
    result=_match_features_support(a,b,cv2,matcher)
    if result is None:
        return None
    stats,left,right=result

    def membership(points,size,regions):
        normalized=points/np.asarray(size,dtype=np.float64)
        inside=np.zeros(len(points),dtype=bool)
        for x0,y0,x1,y1 in regions:
            inside|=((normalized[:,0]>=x0)&(normalized[:,0]<x1)&
                      (normalized[:,1]>=y0)&(normalized[:,1]<y1))
        return inside

    left_inside=membership(left,a.size,first)
    right_inside=membership(right,b.size,second)
    return {"statistics":stats,
            "first_region_inliers":int(left_inside.sum()),
            "second_region_inliers":int(right_inside.sum()),
            "both_region_inliers":int((left_inside&right_inside).sum()),
            "either_region_inliers":int((left_inside|right_inside).sum())}


def geometric_candidates(samples, *, max_pairs=10_000, max_matches=1000, exclude_regions=()):
    """Enumerate cross-split pairs under explicit CPU/memory/output limits."""
    regions=normalize_regions(exclude_regions)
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
        representations=[features(s.path,cv2,detector,regions) for s in samples]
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
        result={"algorithm":ALGORITHM,"opencv_version":cv2.__version__,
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
        if regions:
            fractions=[f.excluded_fraction for f in representations]
            result["exclusion"]={"scope":"same_rectangles_all_raw_rasters",
                "rectangles":[list(r) for r in regions],
                "max_resized_excluded_fraction":max(fractions,default=0.),
                "min_resized_excluded_fraction":min(fractions,default=0.),
                "boundary_keypoints_rejected":sum(f.boundary_keypoints_rejected for f in representations),
                "support_radius_factor":SUPPORT_RADIUS_FACTOR,
                "support_radius_padding_pixels":2,
                "original_images_modified":False}
            result["limitations"].append("Excluded regions remove potential evidence; compare against an unmasked scan.")
        return result
    finally:
        cv2.setNumThreads(previous_threads)
