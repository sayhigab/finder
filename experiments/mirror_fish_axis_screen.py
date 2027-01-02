"""Geometry-only screen using licensed, external *annotated landmarks*, not pixels."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

VIEWS = ('main', 'top', 'right')
PARTS = ('chin_tip', 'chin3_4', 'chin_half', 'chin1_4', 'chin_base', 'head',
         'mid', 'tail_neck', 'caudal_v', 'caudal_d', 'pectoral_L_base',
         'pectoral_L', 'pectoral_R_base', 'pectoral_R', 'dorsal', 'anal', 'fork')
ANCHORS = ('head', 'mid', 'tail_neck', 'fork')
METHODS = ('A_image_long_axis', 'B_point_pca', 'C_head_fork_oracle')
OOD_PIN = '3bfcddcba2ac5bde934128cfcc53bca43202c5275da7a0f854f490d699418178'
IND_PIN = '23b92493a50a42a40da65aca08b67052c4ad85d35536b118f218a6cb384000ce'
MAX_BYTES = 1_000_000
PATH = re.compile(r'labeled-data/([A-Za-z0-9_-]+)/img[0-9]+\.png\Z')


def read_pinned(path, pin):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('Unexpected annotation bytes')
    return raw


def parse_csv(raw, expected_rows, *, points=True):
    rows = list(csv.reader(io.StringIO(raw.decode('utf-8-sig'))))
    labels = [f'{p}_{v}' for v in VIEWS for p in PARTS for _ in (0, 1)]
    if len(rows) != expected_rows + 3 or any(len(row) != 103 for row in rows):
        raise ValueError('Unexpected CSV dimensions')
    if (rows[0][0] != 'scorer' or not rows[0][1] or
            len(set(rows[0][1:])) != 1 or rows[1] != ['bodyparts', *labels] or
            rows[2] != ['coords', *(['x', 'y'] * 51)]):
        raise ValueError('Unexpected CSV header')
    seen = set()
    result = []
    for row in rows[3:]:
        match = PATH.fullmatch(row[0])
        if not match or row[0] in seen:
            raise ValueError('Bad or duplicate annotation row')
        seen.add(row[0])
        grouped = {}
        if points:
            for idx, view in enumerate(VIEWS):
                vals = row[1 + 34 * idx:1 + 34 * (idx + 1)]
                grouped[view] = {}
                for i, part in enumerate(PARTS):
                    x, y = vals[2*i:2*i+2]
                    if not x and not y:
                        continue
                    if not x or not y:
                        raise ValueError('Half-missing coordinate pair')
                    xy = float(x), float(y)
                    if any(not math.isfinite(v) or abs(v) > 100_000 for v in xy):
                        raise ValueError('Invalid coordinate')
                    grouped[view][part] = xy
        result.append((match.group(1), grouped))
    return result


def dot(a, b):
    return a[0]*b[0] + a[1]*b[1]


def sub(a, b):
    return a[0]-b[0], a[1]-b[1]


def axes(points):
    vals = tuple(points.values())
    xs, ys = zip(*vals)
    directed = sub(points['fork'], points['head'])
    if math.hypot(*directed) == 0:
        return dict.fromkeys(METHODS)
    # An exact tie has no favoured image axis; abstain rather than guess.
    span_x, span_y = max(xs)-min(xs), max(ys)-min(ys)
    a = (1., 0.) if span_x > span_y else (0., 1.) if span_y > span_x else None
    mx, my = statistics.mean(xs), statistics.mean(ys)
    xx = sum((x-mx)**2 for x in xs)
    yy = sum((y-my)**2 for y in ys)
    xy = sum((x-mx)*(y-my) for x,y in vals)
    gap = math.hypot(xx-yy, 2*xy)
    # Relative tie tolerance only for round-off, not quality tuning.
    if gap <= 1e-12 * (xx+yy):
        b = None
    else:
        angle = .5 * math.atan2(2*xy, xx-yy)
        b = math.cos(angle), math.sin(angle)
    result = {}
    for method, axis in zip(METHODS, (a, b, directed)):
        sign = 0 if axis is None else dot(axis, directed)
        if axis is None or abs(sign) <= 1e-12 * math.hypot(*axis)*math.hypot(*directed):
            result[method] = None
        else:
            axis = axis if sign > 0 else (-axis[0], -axis[1])
            norm = math.hypot(*axis)
            result[method] = (axis[0]/norm, axis[1]/norm)
    return result


def compare(points):
    if any(p not in points for p in ANCHORS):
        return None
    result = {}
    for method, axis in axes(points).items():
        if axis is None:
            result[method] = (False,) * 4, True
            continue
        positions = {p: dot(xy, axis) for p,xy in points.items()}
        lo, hi = min(positions.values()), max(positions.values())
        if hi <= lo:
            result[method] = (False,) * 4, True
            continue
        v = [(positions[p]-lo)/(hi-lo) for p in ANCHORS]
        result[method] = (v[0] <= 1/3, 1/3 <= v[1] <= 2/3,
                          v[2] >= 2/3, v[3] >= 2/3), False
    return result


def summarize(results):
    """Each record is one view-level result, grouped by opaque session string."""
    sessions = defaultdict(list)
    for group, row in results:
        sessions[group].append(row)
    methods = {}
    for method in METHODS:
        group_rates = [statistics.mean(all(r[method][0]) for r in rows)
                       for rows in sessions.values()]
        methods[method] = {
            'qualified_views': sum(all(r[method][0]) for _,r in results),
            'abstained_views': sum(r[method][1] for _,r in results),
            'qualified_session_macro': round(statistics.mean(group_rates), 6) if group_rates else None,
            'anchor_retained_views': {p:sum(r[method][0][i] for _,r in results)
                                      for i,p in enumerate(ANCHORS)},
        }
    return {'eligible_views':len(results), 'represented_sessions':len(sessions), 'methods':methods}


def evaluate(ind, ood):
    ind_groups = {g for g,_ in ind}
    ood_groups = {g for g,_ in ood}
    if ind_groups & ood_groups:
        raise ValueError('Session folder present in both source splits')
    results = {v:[] for v in VIEWS}
    missing = {v:Counter() for v in VIEWS}
    frame_eligibility = Counter()
    disagree = Counter()
    for group, views in ood:
        eligible = []
        for view in VIEWS:
            points = views[view]
            missing[view].update(p for p in ANCHORS if p not in points)
            r = compare(points)
            if r is not None:
                results[view].append((group, r))
                eligible.append(r)
        frame_eligibility[len(eligible)] += 1
        if len(eligible) >= 2:
            for method in METHODS:
                disagree[method] += len({all(r[method][0]) for r in eligible}) > 1
    return {
        'schema':'finder-mirror-fish-axis-screen-v1',
        'scope':'annotated-coordinate geometry only, no pixels or species prediction',
        'ind_frames':len(ind), 'ind_session_folders':len(ind_groups),
        'ood_frames':len(ood), 'ood_session_folders':len(ood_groups),
        'overlap_session_folders':0,
        'not_independent_individual_count':True,
        'view_missing_anchor_counts':{v:{p:missing[v][p] for p in ANCHORS} for v in VIEWS},
        'frames_by_eligible_views':{str(n):frame_eligibility[n] for n in range(4)},
        'frames_multiple_eligible_views':sum(frame_eligibility[n] for n in (2,3)),
        'frames_with_qualification_disagreement':{m:disagree[m] for m in METHODS},
        'overall':summarize([row for v in VIEWS for row in results[v]]),
        'by_view':{v:summarize(results[v]) for v in VIEWS},
        'species_accuracy':None, 'scientific_validation':False, 'model_eligible':False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('ind', type=Path)
    parser.add_argument('ood', type=Path)
    a = parser.parse_args(argv)
    ind = parse_csv(read_pinned(a.ind, IND_PIN), 373, points=False)
    ood = parse_csv(read_pinned(a.ood, OOD_PIN), 94)
    print(json.dumps(evaluate(ind,ood), sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
