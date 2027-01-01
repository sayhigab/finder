"""Query-only encoded-RGB gain stress on previously viewed bank16 focal crops."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows
from finder_audit import naso_field_views as v
from finder_audit import source_photo_palette as palette
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_rights_hold as rights

PLAN = '497aa2820325fb54936eb2b40c2160b97fd99a846adc5d752b62afb206a84d9b'
GAINS = dict(neutral=(100,100,100), cyan=(55,85,100), warm=(100,85,55), dark=(70,70,70))
METHODS = ('hsv', 'rgb_chromaticity', 'channel_mean_chromaticity')


def perturb(im, gains):
    if im.mode != 'RGB' or tuple(gains) not in GAINS.values():
        raise ValueError('Frozen RGB perturbation required')
    rgb = np.asarray(im, dtype=np.uint16)
    out = (rgb * np.asarray(gains, dtype=np.uint16) + 50) // 100
    return Image.fromarray(out.astype(np.uint8))


def normalized_chroma(im):
    """Relative channel means, not physical color correction; zero stays zero."""
    rgb = np.asarray(im, dtype=np.float64)
    means = rgb.mean(axis=(0,1))
    normalized = rgb / np.where(means > 0, means, 1)
    total = normalized.sum(axis=2)
    denom = np.where(total > 0, total, 1)
    red = np.minimum((12 * normalized[:,:,0] / denom).astype(np.int64), 11)
    green = np.minimum((12 * normalized[:,:,1] / denom).astype(np.int64), 11)
    ids = np.where(total == 0, 144, red*12+green)
    return np.bincount(ids.ravel(), minlength=145).astype(np.float64) / total.size


def features(im):
    return {**palette.histograms(im), 'channel_mean_chromaticity':normalized_chroma(im)}


def evaluate(rows, all_rows, images):
    supported, no_match, no_contrast = s.comparison_support(rows, all_rows)
    neutral = [features(im) for im in images]
    baseline = {}
    result = {}
    for name, gains in GAINS.items():
        changed = [features(perturb(im, gains)) for im in images]
        per = {}
        for method in METHODS:
            top = {}
            for i, indices in supported:
                top[i] = min(indices, key=lambda j: (-palette.affinity(changed[i][method],neutral[j][method]),rows[j]['sha256']))
            if name == 'neutral':
                baseline[method] = top
            per[method] = dict(nominal_neighbor_hits=sum(rows[i]['taxon']['name']==rows[j]['taxon']['name'] for i,j in top.items()),
                               same_top_reference_as_neutral=sum(baseline[method][i]==j for i,j in top.items()),
                               mean_self_affinity=round(float(np.mean([palette.affinity(a[method],b[method]) for a,b in zip(neutral,changed)])),6))
        result[name] = per
    return dict(assets=len(rows), supported_queries=len(supported), supported_target_taxa=len({rows[i]['taxon']['name'] for i,_ in supported}),
                queries_without_nominal_match=no_match, queries_without_contrast=no_contrast, comparisons=result)


def run(folder, plan):
    if digest(plan.read_bytes()) != PLAN:
        raise ValueError('Frozen plan mismatch')
    with ExitStack() as stack:
        z = {}
        for name, sha in list(ARCHIVES.items())[:3]:
            path=folder/name
            if digest(path.read_bytes()) != sha:
                raise ValueError('Private archive pin mismatch')
            z[name]=stack.enter_context(ZipFile(path))
        meta=z['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        registry=manifest_rows(meta,'registry16.json',REG)
        rows=registry['rows']
        held=rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,rows)
        closure=rights.linked_digital_tokens(rows,held)
        eligible={r['record_id']:r for r in rows if r['record_id'] not in closure and
                  r['modality'] in s.MODALITIES and r['taxon']['name'] in s.LABELS and
                  registry['audit'][r['record_id']]['state'] in s.STATES}
        boxes=s.boxes_manifest(pin(meta,'boxes-rights-hold-registry16.json',BOX),REG,eligible)
        rights.require_all_linked_gallery_held(rows,held,set(boxes))
        gallery=[eligible[k] for k in sorted(boxes)]
        if len(rows)!=85 or len(gallery)!=14 or len(held)!=1 or len(closure)!=1:
            raise ValueError('Frozen cohort changed')
        locators={x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        images=[]
        for row in gallery:
            item=locators[row['file']]
            if item['sha256']!=row['sha256'] or item['bytes']!=row['bytes']:
                raise ValueError('Locator differs')
            raw=pin(z[item['archive']],item['entry'],row['sha256'])
            if len(raw)!=row['bytes']:
                raise ValueError('Image size differs')
            images.append(s.crop_image(v._image(raw),boxes[row['record_id']]))
        strict=[i for i,r in enumerate(gallery) if r['modality']=='natural_underwater']
        if len(strict)!=8:
            raise ValueError('Strict subset changed')
        return dict(schema='finder-colour-gain-replay-v1',plan_sha256=PLAN,registry_sha256=REG,
                    held_assets_not_decoded=len(closure),cohorts={
                        'historical_mixed_gallery':evaluate(gallery,rows,images),
                        'strict_natural_only':evaluate([gallery[i] for i in strict],rows,[images[i] for i in strict])},
                    synthetic_variants_per_source=3,physical_colour_certified=False,
                    independent_accuracy=False,training_performed=False,model_eligible=False)


if __name__=='__main__':
    if len(sys.argv)!=3:
        raise SystemExit('Usage: script bank16_archive_folder frozen_plan')
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
