"""Development-only geometry of frame pairs, with declared graphic masks.

No classifier, audio processing, species inference, split edits, automatic
duplicate decision or publication of frames. Adjacent frames can share scene
content despite being distinct pixels. Clip labels are private ordinals, not
biological groups. Only use frames derived from authorized media sources.
"""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys
import tempfile

from finder_audit import geometric_duplicates as g
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_registry as r

MAX_FRAMES = 64
MAX_MANIFEST = 1024*1024


def frame_rows(raw):
    obj=json.loads(raw)
    if not isinstance(obj,list) or not 2<=len(obj)<=MAX_FRAMES:
        r.fail("Bounded frame list required")
    seen_files, seen_times=set(),set()
    for row in obj:
        r.keys(row,("clip_index","seconds","file","sha256","bytes"))
        v._name(row["file"])
        if (type(row["clip_index"]) is not int or row["clip_index"]<1
                or type(row["seconds"]) is not int or row["seconds"]<0
                or type(row["bytes"]) is not int or not 0<row["bytes"]<=h.MAX_IMAGE_BYTES
                or not h._sha(row["sha256"])):
            r.fail("Invalid frame declaration")
        key=(row["clip_index"],row["seconds"])
        if row["file"] in seen_files or key in seen_times:
            r.fail("Repeated frame path or timestamp within clip")
        seen_files.add(row["file"]);seen_times.add(key)
    if len({row["clip_index"] for row in obj})<2:
        r.fail("At least two declared clips required")
    return obj


def pair_comparison(reps,cv2,matcher,regions):
    counts=Counter()
    cross=[]
    for (ra,a,ma),(rb,b,mb) in combinations(reps,2):
        group="same_clip" if ra["clip_index"]==rb["clip_index"] else "cross_clip"
        raw=g.match_support_regions(a,b,cv2,matcher,
                                    first_regions=regions,second_regions=regions)
        masked=g.match_features(ma,mb,cv2,matcher)
        counts[(group,"pairs")]+=1
        counts[(group,"exact_bytes")]+=int(ra["sha256"]==rb["sha256"])
        counts[(group,"raw")]+=int(raw is not None)
        counts[(group,"masked")]+=int(masked is not None)
        if group=="cross_clip" and (raw is not None or masked is not None):
            clip_pair=tuple(sorted((ra["clip_index"],rb["clip_index"])))
            cross.append({"a":ra["clip_index"],"b":rb["clip_index"],
                          "a_second":ra["seconds"],"b_second":rb["seconds"],
                          "clip_pair":clip_pair,"raw_region_support":raw,"masked":masked})
    raw=[x for x in cross if x["raw_region_support"] is not None]
    masked=[x for x in cross if x["masked"] is not None]
    intersection=sum(x["masked"] is not None for x in raw)
    all_inside=sum(x["raw_region_support"]["both_region_inliers"]==
                   x["raw_region_support"]["statistics"]["inliers"] for x in raw)
    majority_inside=sum(2*x["raw_region_support"]["both_region_inliers"]>
                        x["raw_region_support"]["statistics"]["inliers"] for x in raw)
    agg={"schema":"finder-video-scene-qc-development-v1","usage":r.USAGE,
         "frames":len(reps),"clips":len({x[0]["clip_index"] for x in reps}),
         "regions_excluded":regions,"opencv_version":cv2.__version__,
         "pairs":{group:{method:counts[(group,method)] for method in
                 ("pairs","exact_bytes","raw","masked")} for group in ("same_clip","cross_clip")},
         "cross_clip_distinct_pairs_raw":len({x["clip_pair"] for x in raw}),
         "cross_clip_distinct_pairs_masked":len({x["clip_pair"] for x in masked}),
         "cross_clip_raw_and_masked":intersection,
         "cross_clip_raw_only":len(raw)-intersection,
         "cross_clip_masked_only":len(masked)-intersection,
         "cross_clip_raw_all_inliers_in_both_regions":all_inside,
         "cross_clip_raw_majority_inliers_in_both_regions":majority_inside,
         "identity_certified":False,"group_independence_certified":False,
         "training_performed":False,"scientific_validation":False}
    return agg,cross


def run(root,manifest,pin,regions,usage):
    if usage!=r.USAGE:
        r.fail("Explicit development-only usage required")
    regions=g.normalize_regions(regions)
    if not regions:
        r.fail("Declare at least one inspected overlay region")
    cv2=g._opencv()
    threads=cv2.getNumThreads();cv2.setNumThreads(1)
    try:
        with v._root_fd(root) as fd:
            raw=v._private_read(fd,manifest,MAX_MANIFEST,"frame manifest")
            v._pin(raw,pin,"frame manifest")
            rows=frame_rows(raw)
            if manifest in {x["file"] for x in rows}:
                r.fail("Manifest and frame must be distinct")
            detector=cv2.SIFT_create(nfeatures=g.KEYPOINT_LIMIT)
            matcher=cv2.BFMatcher(cv2.NORM_L2)
            reps=[]
            with tempfile.TemporaryDirectory(prefix="scene-qc-",dir=root) as tmp:
                path=Path(tmp)/"oriented.png"
                for row in rows:
                    data=v._private_read(fd,row["file"],h.MAX_IMAGE_BYTES,"frame")
                    if len(data)!=row["bytes"]:
                        r.fail("Frame byte count mismatch")
                    v._pin(data,row["sha256"],"frame")
                    im=v._image(data)
                    if im.width*im.height>g.MAX_PIXELS:
                        r.fail("Geometry pixel cap exceeded")
                    im.save(path,format="PNG")
                    reps.append((row,g.features(path,cv2,detector),
                                 g.features(path,cv2,detector,regions)))
                return pair_comparison(reps,cv2,matcher,regions)
    finally:
        cv2.setNumThreads(threads)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    p.add_argument("--manifest",required=True)
    p.add_argument("--manifest-sha256",required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    p.add_argument("--region",type=float,nargs=4,action="append",required=True)
    p.add_argument("--private-candidates",required=True)
    a=p.parse_args(argv)
    try:
        v._name(a.private_candidates)
        with v._root_fd(a.private_root) as fd:
            if v._exists_at(fd,a.private_candidates):
                r.fail("Candidate output already exists")
        aggregate,cross=run(a.private_root,a.manifest,a.manifest_sha256,a.region,a.usage)
        with v._root_fd(a.private_root) as fd:
            r.output_file(fd,a.private_candidates,json.dumps(cross,sort_keys=True,
                          allow_nan=False).encode())
    except (h.NasoFieldError,ValueError,TypeError,OSError,RuntimeError,KeyError):
        print("Video scene study blocked: invalid private inputs or runtime.",file=sys.stderr)
        return 2
    print(json.dumps(aggregate,indent=2,sort_keys=True,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
