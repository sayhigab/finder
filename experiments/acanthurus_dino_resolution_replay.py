"""Pinned retrospective DINOv2 resolution comparison; not a benchmark."""
from contextlib import ExitStack
import json
from pathlib import Path
import socket
import statistics
import sys
import time
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import Image
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows
from finder_audit import fish_dev_retrieval as d, naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_retrieval as s, source_photo_rights_hold as rights

PLAN = '7ced84a240a8a0fcbd6bf2bfbeed507b9843be4eda5b95c0b0eca130893078be'
SIZES = (224, 336, 448)


def preprocess(im, size):
    if size not in SIZES or im.mode != 'RGB':
        raise ValueError('Unsupported size or image mode')
    scale = size / max(im.size)
    nw, nh = (max(1, min(size, round(x * scale))) for x in im.size)
    canvas = Image.new('RGB', (size, size), h.FILL)
    canvas.paste(im.resize((nw, nh), Image.Resampling.BICUBIC), ((size-nw)//2, (size-nh)//2))
    x = np.asarray(canvas, dtype=np.float32) / np.float32(255)
    x = (x - np.asarray(h.MEAN, dtype=np.float32)) / np.asarray(h.STD, dtype=np.float32)
    return np.ascontiguousarray(x.transpose(2, 0, 1)[None], dtype=np.float32)


def descriptor(model, im, size):
    import torch
    x = preprocess(im, size)
    with torch.inference_mode():
        tokens = model(pixel_values=torch.from_numpy(x)).last_hidden_state
        if (tuple(tokens.shape) != (1, 1+(size//14)**2, h.FEATURES)
                or tokens.dtype != torch.float32 or tokens.device.type != 'cpu'
                or not bool(torch.isfinite(tokens).all())):
            raise ValueError('Unexpected interpolated token grid')
        y = tokens[0, 0].numpy().copy()
    return d._checked_unit(y)


def summarize(rows, all_rows, images, vecs, indices, prior_hits):
    subset = [rows[i] for i in indices]
    sup, no_match, no_contrast = s.comparison_support(subset, all_rows)
    sup = [(indices[i], [indices[j] for j in js]) for i, js in sup]
    base = None
    out = {}
    for size in SIZES:
        # Tie-breaking identical to the previously fixed replay.
        top = {i: min(js, key=lambda j: (-float(np.dot(vecs[size][i], vecs[size][j])), rows[j]['sha256']))
               for i, js in sup}
        hit = {i: rows[i]['taxon']['name'] == rows[j]['taxon']['name'] for i, j in top.items()}
        if base is None:
            if sum(hit.values()) != prior_hits:
                raise ValueError('Baseline nominal retrieval does not replay')
            base = (top, hit)
        high = [i for i in top if max(images[i].size) >= 448]
        out[str(size)] = dict(native_long_edge_at_least_input=sum(max(images[i].size) >= size for i in indices),
            nominal_neighbor_hits=sum(hit.values()), changed_top_label=sum(rows[j]['taxon']['name'] != rows[base[0][i]]['taxon']['name'] for i,j in top.items()),
            paired_wins=sum(hit[i] and not base[1][i] for i in hit), paired_losses=sum(base[1][i] and not hit[i] for i in hit),
            high_native_query_hits=sum(hit[i] for i in high), high_native_supported_queries=len(high))
    return dict(assets=len(indices), supported_queries=len(sup), queries_without_nominal_match=no_match,
                queries_without_contrast=no_contrast, sizes=out)


def load_cohort(folder):
    with ExitStack() as stack:
        zs = {}
        for name, sha in list(ARCHIVES.items())[:3]:
            path = folder/name
            if digest(path.read_bytes()) != sha: raise ValueError('Archive pin mismatch')
            zs[name] = stack.enter_context(ZipFile(path))
        meta = zs['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        obj = manifest_rows(meta,'registry16.json',REG)
        all_rows = obj['rows']
        hold = rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,all_rows)
        closure = rights.linked_digital_tokens(all_rows,hold)
        eligible = {x['record_id']:x for x in all_rows if x['record_id'] not in closure and
                    x['modality'] in s.MODALITIES and x['taxon']['name'] in s.LABELS and
                    obj['audit'][x['record_id']]['state'] in s.STATES}
        boxes = s.boxes_manifest(pin(meta,'boxes-rights-hold-registry16.json',BOX),REG,eligible)
        rights.require_all_linked_gallery_held(all_rows,hold,set(boxes))
        rows = [eligible[k] for k in sorted(boxes)]
        if len(all_rows) != 85 or len(rows) != 14 or len(closure) != 1:
            raise ValueError('Frozen cohort changed')
        locations = {x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        images = []
        for row in rows:
            item = locations[row['file']]
            if item['sha256'] != row['sha256'] or item['bytes'] != row['bytes']: raise ValueError('Locator differs')
            raw = pin(zs[item['archive']],item['entry'],row['sha256'])
            if len(raw) != row['bytes']: raise ValueError('Size differs')
            images.append(s.crop_image(v._image(raw),boxes[row['record_id']]))
    return rows, all_rows, images


def run(folder, plan, runtime):
    if digest(plan.read_bytes()) != PLAN: raise ValueError('Plan pin mismatch')
    rows, all_rows, images = load_cohort(folder)
    strict = [i for i,x in enumerate(rows) if x['modality']=='natural_underwater']
    if len(strict)!=8: raise ValueError('Strict cohort changed')
    if any(not np.array_equal(preprocess(im,224), h.preprocess_image_bytes(v._png(im))) for im in images):
        raise ValueError('Baseline preprocessing mismatch')
    vecs, durations = {}, {}
    with patch.object(socket.socket,'connect',d._network_blocked), patch.object(socket.socket,'connect_ex',d._network_blocked), patch.object(socket,'create_connection',d._network_blocked):
        import torch
        import transformers
        import safetensors
        if (torch.__version__,transformers.__version__,safetensors.__version__) != ('2.6.0+cpu','4.48.3','0.5.3'):
            raise ValueError('Frozen CPU runtime mismatch')
        d.configure_cpu_threads(torch)
        model = h.load_backbone_bytes((runtime/'model.safetensors').read_bytes(),(runtime/'config.json').read_bytes())
        for size in SIZES:
            descriptor(model,images[0],size)  # warm-up only
            vecs[size] = []
            timings = []
            for im in images:
                start = time.perf_counter()
                vecs[size].append(descriptor(model,im,size))
                timings.append(time.perf_counter()-start)
            durations[str(size)] = round(statistics.median(timings),6)
    return dict(schema='finder-dino-resolution-replay-v1',plan_sha256=PLAN,registry_sha256=REG,
                backbone_sha256=h.BACKBONE_SHA256,patch_grids={str(size):size//14 for size in SIZES},
                cohorts={'historical_mixed_gallery':summarize(rows,all_rows,images,vecs,list(range(14)),9),
                         'strict_natural_only':summarize(rows,all_rows,images,vecs,strict,5)},
                accepted_species_identifications=0, independent_accuracy=False,training_performed=False,model_eligible=False), durations


if __name__ == '__main__':
    if len(sys.argv)!=4: raise SystemExit('Usage: script bank_folder plan runtime')
    results, times = run(*(Path(x) for x in sys.argv[1:]))
    print(json.dumps(results,sort_keys=True,indent=2,allow_nan=False))
    print(json.dumps({'median_cpu_seconds_per_crop':times},sort_keys=True),file=sys.stderr)
