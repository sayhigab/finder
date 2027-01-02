"""Retrospective competing-body veto comparison; not ownership truth."""
from collections import Counter
import io
import json
import math
from pathlib import Path
import sys
from zipfile import ZipFile

from PIL import Image, ImageDraw
from experiments.fish_part_association_geometry import (
    ARCHIVE, PREFIX, area, center, center_in, contained, digest, evaluate,
    intersection, parse_labels,
)

PLAN = 'a8b979f68e236e5ffed08fd1f6344f52d75c36d9d205aac7dd6ab235a57fecca'
EXCLUDED = {
    '015082f845d421c7014e681e6d435900a8173789e4fcda1a190b16cd56b7f8a6',
    '06771fd138a61a3cd97632780a99e6dde9116b3e71aa6891edbc9b4adeffe2e2',
    '0777be897ce769ff922bece71dd3939a9b2ff2c02ad917544b27386e49575f70',
    'bda255b07672674bfeebb7aba1bf9eda09af30458fdab3e3c9d14197b7c27818',
}
CATEGORIES = ('mixed_D_E_only', 'D_only', 'E_only', 'both', 'F_retained')


def classify(heads, tails, bodies, size):
    """Return one row per body, preserving baseline candidate or abstention."""
    w, h = size
    rows = []
    for i, body in enumerate(bodies):
        hs = [j for j, part in enumerate(heads) if contained(part, body)]
        ts = [j for j, part in enumerate(tails) if contained(part, body)]
        row = dict(body=i, pair=None, C=False, D=False, E=False, F=False,
                   category='C_refused')
        rows.append(row)
        if len(hs) != 1 or len(ts) != 1:
            continue
        head, tail = heads[hs[0]], tails[ts[0]]
        competitors = [other for j, other in enumerate(bodies) if j != i]
        if any(contained(part, other) for part in (head, tail) for other in competitors):
            continue
        x1, y1 = center(head)
        x2, y2 = center(tail)
        diag = math.hypot((body[2]-body[0])*w, (body[3]-body[1])*h)
        if intersection(head, tail) > 0 or math.hypot((x1-x2)*w, (y1-y2)*h) < .35*diag:
            continue
        d = not any(center_in(part, other) for part in (head, tail) for other in competitors)
        e = not any(intersection(part, other)/area(part) >= .20
                    for part in (head, tail) for other in competitors)
        category = 'F_retained' if d and e else 'D_only' if not d and e else 'E_only' if d and not e else 'both'
        row.update(pair=[hs[0], ts[0]], C=True, D=d, E=e, F=d and e, category=category)
    if sum(r['C'] for r in rows) != evaluate(heads, tails, bodies, size)['C_conservative']:
        raise ValueError('Immutable baseline disagreement')
    return rows


def count(rows):
    result = Counter(dict(scenes=1, bodies=len(rows)))
    for k in ('C', 'D', 'E', 'F'):
        result[k] = sum(r[k] for r in rows)
    for k in CATEGORIES[1:] + ('C_refused',):
        result[k] = sum(r['category'] == k for r in rows)
    return result


def render(z, chosen, directory):
    directory.mkdir(exist_ok=False, parents=True)
    private_map = {}
    for index, (category, sha, name, rows) in enumerate(
        sorted(chosen, key=lambda x: digest(('finder-body-veto-20270102:'+x[1]).encode())), 1
    ):
        key = f'V{index:02d}'
        with Image.open(io.BytesIO(z.read(name))) as raw:
            im = raw.convert('RGB')
        labels, _ = parse_labels(z.read(name[:-4]+'.txt'))
        im.thumbnail((1600, 1600))
        im.save(directory/(key+'-plain.png'))
        draw = ImageDraw.Draw(im)
        w, h = im.size
        for boxes, prefix, color in zip(labels, ('H','T','B'), ('red','cyan','yellow')):
            for j, box in enumerate(boxes, 1):
                x0,y0,x1,y1=(box[0]*w,box[1]*h,box[2]*w,box[3]*h)
                draw.rectangle((x0,y0,x1,y1),outline=color,width=3)
                draw.text((x0+2,y0+2),f'{prefix}{j}',fill=color,stroke_width=2,stroke_fill='black')
        im.save(directory/(key+'-overlay.png'))
        private_map[key] = dict(category=category, sha256=sha, filename=name, rows=rows)
    (directory/'selection-private.json').write_text(json.dumps(private_map,indent=2,sort_keys=True)+'\n')


def run(archive, plan, review_dir=None):
    if digest(archive.read_bytes()) != ARCHIVE or digest(plan.read_bytes()) != PLAN:
        raise ValueError('Pin mismatch')
    fresh = Counter()
    cohorts = {k: Counter() for k in ('zero_body','one_body','multi_body')}
    dev = Counter()
    candidates = {k: [] for k in CATEGORIES}
    seen = set()
    excluded_seen = set()
    with ZipFile(archive) as z:
        names = sorted(n for n in z.namelist() if n.endswith('.jpg'))
        if len(names) != 600 or len(set(z.namelist())) != 1201:
            raise ValueError('Inventory differs')
        if z.read(PREFIX+'classes.txt').decode('ascii').splitlines() != ['kepala','ekor','ikan']:
            raise ValueError('Class order differs')
        for name in names:
            data = z.read(name)
            sha = digest(data)
            if sha in seen:
                raise ValueError('Unexpected exact duplicate')
            seen.add(sha)
            with Image.open(io.BytesIO(data)) as im:
                size = im.size
                im.verify()
            labels, _ = parse_labels(z.read(name[:-4]+'.txt'))
            rows = classify(*labels, size)
            stats = count(rows)
            if sha in EXCLUDED:
                excluded_seen.add(sha)
                dev.update(stats)
                continue
            fresh.update(stats)
            cohort = 'zero_body' if not rows else 'one_body' if len(rows)==1 else 'multi_body'
            cohorts[cohort].update(stats)
            if cohort != 'multi_body':
                continue
            categories = {r['category'] for r in rows}
            if {'D_only','E_only'} <= categories:
                categories.add('mixed_D_E_only')
            for k in CATEGORIES:
                if k in categories:
                    candidates[k].append((sha,name,rows))
        if excluded_seen != EXCLUDED or fresh['scenes'] != 596:
            raise ValueError('Excluded set differs')
        chosen = []
        used = set()
        for k in CATEGORIES:
            avail = [item for item in candidates[k] if item[0] not in used]
            if avail:
                sha,name,rows=min(avail,key=lambda x:x[0])
                used.add(sha)
                chosen.append((k,sha,name,rows))
        if review_dir is not None:
            render(z,chosen,review_dir)
    return dict(schema='finder-fish-competing-body-veto-v1',archive_sha256=ARCHIVE,
                plan_sha256=PLAN,fresh=dict(fresh),fresh_cohorts={k:dict(v) for k,v in cohorts.items()},
                development=dict(dev),candidate_scene_counts={k:len(v) for k,v in candidates.items()},
                review_scenes=len(chosen),ownership_truth=False,species_accuracy=False,
                training_performed=False,model_eligible=False)


if __name__ == '__main__':
    if len(sys.argv) not in (3,4):
        raise SystemExit('Usage: script archive plan [new-private-review-dir]')
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]) if len(sys.argv)==4 else None),
                     indent=2,sort_keys=True,allow_nan=False))
