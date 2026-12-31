"""Inspect region support of a single private development copy candidate.

The region is externally declared after visual inspection. The result is
diagnostic only: it cannot decide duplication, rights or biological identity.
No source ID, coordinates of keypoints, photos or candidate records emitted.
"""
import argparse
import json
from pathlib import Path
import sys
import tempfile

from finder_audit import geometric_duplicates as g
from finder_audit import naso_field_head as h
from finder_audit import naso_field_views as v
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_rights_hold as rights

from fish_geometry_copy_compare import allowed_rows, _read, MAX_ROWS, METHODS


def run(root, registry, registry_pin, holds, holds_pin, candidates, candidates_pin,
        ordinal, first_region, second_region):
    first = g.normalize_regions([first_region])
    second = g.normalize_regions([second_region])
    if type(ordinal) is not int or ordinal < 1:
        r.fail("Choose one one-based private candidate ordinal")
    cv2 = g._opencv()
    threads = cv2.getNumThreads()
    cv2.setNumThreads(1)
    try:
        with v._root_fd(root) as fd:
            rows = r.read_input(fd, registry, registry_pin, r.REGISTRY)["rows"]
            if len(rows) > MAX_ROWS:
                r.fail("Bounded development registry required")
            data = v._private_read(fd, holds, rights.MAX_JSON, "rights hold")
            v._pin(data, holds_pin, "rights hold")
            held = rights.read_holds(data, registry_pin, rows)
            permitted, _ = allowed_rows(rows, held)
            by_id = {row["record_id"]: row for row in permitted}
            raw = v._private_read(fd, candidates, rights.MAX_JSON, "candidate list")
            v._pin(raw, candidates_pin, "candidate list")
            pairs = json.loads(raw)
            if (not isinstance(pairs, list) or not 1 <= ordinal <= len(pairs)
                    or len(pairs) > MAX_ROWS*(MAX_ROWS-1)//2):
                r.fail("Invalid private candidate list")
            pair = pairs[ordinal-1]
            if (not isinstance(pair, dict) or set(pair) != {"left","right","methods"}
                    or not isinstance(pair["methods"], dict)
                    or set(pair["methods"]) != set(METHODS)
                    or any(type(flag) is not bool for flag in pair["methods"].values())
                    or pair["methods"]["sift"] is not True
                    or pair["left"] == pair["right"]
                    or pair["left"] not in by_id or pair["right"] not in by_id):
                r.fail("Declared raw SIFT candidate with permitted rights required")
            a,b = by_id[pair["left"]],by_id[pair["right"]]
            detector = cv2.SIFT_create(nfeatures=g.KEYPOINT_LIMIT)
            matcher = cv2.BFMatcher(cv2.NORM_L2)
            with tempfile.TemporaryDirectory(prefix="region-diagnostic-",dir=root) as tmp:
                paths = [Path(tmp)/"first.png", Path(tmp)/"second.png"]
                for row,path in zip((a,b),paths):
                    image = v._image(_read(fd,row))
                    if image.width*image.height > g.MAX_PIXELS:
                        r.fail("Geometry pixel limit exceeded")
                    image.save(path,format="PNG")
                fa,fb = [g.features(path,cv2,detector) for path in paths]
                diag = g.match_support_regions(fa,fb,cv2,matcher,
                    first_regions=first,second_regions=second)
                if diag is None:
                    r.fail("Declared raw candidate did not replay")
                ma = g.features(paths[0],cv2,detector,first)
                mb = g.features(paths[1],cv2,detector,second)
                masked = g.match_features(ma,mb,cv2,matcher)
            return {
                "schema":"finder-fish-copy-region-diagnostic-v1",
                "usage":r.USAGE,"opencv_version":cv2.__version__,
                "raw_support":diag,"masked_candidate":masked is not None,
                "masked_support":masked,
                "mask_excluded_fractions":[ma.excluded_fraction,mb.excluded_fraction],
                "boundary_keypoints_rejected":[ma.boundary_keypoints_rejected,
                                               mb.boundary_keypoints_rejected],
                "duplicate_confirmed":False,"model_eligible":False,
                "scientific_validation":False,"independence_certified":False,
            }
    finally:
        cv2.setNumThreads(threads)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    for name in ("registry","registry-sha256","holds","holds-sha256",
                 "candidates","candidates-sha256"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--ordinal",type=int,required=True)
    p.add_argument("--first-region",nargs=4,type=float,required=True)
    p.add_argument("--second-region",nargs=4,type=float,required=True)
    a=p.parse_args(argv)
    try:
        result=run(a.private_root,a.registry,a.registry_sha256,a.holds,a.holds_sha256,
                   a.candidates,a.candidates_sha256,a.ordinal,
                   a.first_region,a.second_region)
    except (h.NasoFieldError,ValueError,TypeError,KeyError,OSError,RuntimeError):
        print("Private copy-region diagnostic blocked: invalid input, rights or replay.",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
