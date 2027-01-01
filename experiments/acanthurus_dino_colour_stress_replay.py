"""Frozen DINOv2 sensitivity to query-only encoded RGB gains."""
from contextlib import ExitStack
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import Image
from experiments.acanthurus_colour_stress_replay import GAINS, perturb
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows
from experiments.acanthurus_mata_documentary_controls import PANELS, REVIEW, union, source_credit
from finder_audit import fish_dev_retrieval as d, naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_retrieval as s, source_photo_rights_hold as rights

PLAN='8b1f6c879fc6829781477cf8f8f5bdbc1c01b1f3c8dcec420cb83bd7ad59e35d'
MATA='b0e02b073ecdfb70d3d820a151d81865d480ead32e1cfba712eb149b33367471'
METHODS=('rgb','grayscale','channel_mean_balance')


def preprocess(im,method):
    if im.mode!='RGB' or method not in METHODS:
        raise ValueError('Fixed RGB preprocessing required')
    if method=='rgb':return im
    if method=='grayscale':return im.convert('L').convert('RGB')
    a=np.asarray(im,dtype=np.float64)
    means=a.mean(axis=(0,1));overall=means.mean()
    balanced=a*np.where(means>0,overall/np.where(means>0,means,1),1)
    return Image.fromarray(np.clip(np.floor(balanced+.5),0,255).astype(np.uint8))


def load_mata(path):
    if digest(path.read_bytes())!=MATA:raise ValueError('Unknown control archive changed')
    with ZipFile(path) as z:
        readings=json.loads(pin(z,'review.json',REVIEW))['readers']
        if len(readings)!=2 or {x['id'] for x in readings}!={'A','B'}:raise ValueError('Review changed')
        result=[]
        for token,_,_,sha in PANELS:
            im=v._image(pin(z,'blind/'+token+'.png',sha))
            if any(x[token]['focal']!='single_complete' or tuple(x[token]['dimensions'])!=im.size for x in readings):
                raise ValueError('Review no longer matches')
            box=union(*[x[token]['bbox'] for x in readings])
            result.append(im.crop(box))
        return result


def rank(query,refs,rows,indices):
    return min(indices,key=lambda j:(-float(np.dot(query,refs[j])),rows[j]['sha256']))


def summarize(rows,all_rows,vecs,indices):
    local_rows=[rows[i] for i in indices]
    supported,no_match,no_contrast=s.comparison_support(local_rows,all_rows)
    supported=[(indices[i],[indices[j] for j in candidates]) for i,candidates in supported]
    out={}
    neutral=vecs['neutral'];baseline={}
    for name in GAINS:
        out[name]={}
        for method in METHODS:
            top={i:rank(vecs[name][method][i],neutral[method],rows,choices) for i,choices in supported}
            if name=='neutral':baseline[method]=top
            out[name][method]=dict(nominal_neighbor_hits=sum(rows[i]['taxon']['name']==rows[j]['taxon']['name'] for i,j in top.items()),
                                    same_top_reference_as_neutral=sum(baseline[method][i]==j for i,j in top.items()),
                                    mean_self_cosine=round(float(np.mean([np.dot(vecs[name][method][i],neutral[method][i]) for i in indices])),6))
    return dict(assets=len(indices),supported_queries=len(supported),supported_target_taxa=len({rows[i]['taxon']['name'] for i,_ in supported}),
                queries_without_nominal_match=no_match,queries_without_contrast=no_contrast,comparisons=out)


def run(folder,plan,mata,runtime):
    if digest(plan.read_bytes())!=PLAN:raise ValueError('Plan pin mismatch')
    with ExitStack() as stack:
        z={}
        for name,sha in list(ARCHIVES.items())[:3]:
            path=folder/name
            if digest(path.read_bytes())!=sha:raise ValueError('Archive pin mismatch')
            z[name]=stack.enter_context(ZipFile(path))
        meta=z['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        obj=manifest_rows(meta,'registry16.json',REG);all_rows=obj['rows']
        hold=rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,all_rows)
        closure=rights.linked_digital_tokens(all_rows,hold)
        eligible={x['record_id']:x for x in all_rows if x['record_id'] not in closure and
                  x['modality'] in s.MODALITIES and x['taxon']['name'] in s.LABELS and
                  obj['audit'][x['record_id']]['state'] in s.STATES}
        boxes=s.boxes_manifest(pin(meta,'boxes-rights-hold-registry16.json',BOX),REG,eligible)
        rights.require_all_linked_gallery_held(all_rows,hold,set(boxes))
        rows=[eligible[k] for k in sorted(boxes)]
        if len(all_rows)!=85 or len(rows)!=14 or len(closure)!=1:raise ValueError('Frozen cohort changed')
        loc={x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        images=[]
        for row in rows:
            item=loc[row['file']]
            if item['sha256']!=row['sha256'] or item['bytes']!=row['bytes']:raise ValueError('Locator differs')
            raw=pin(z[item['archive']],item['entry'],row['sha256'])
            if len(raw)!=row['bytes']:raise ValueError('Size differs')
            images.append(s.crop_image(v._image(raw),boxes[row['record_id']]))
    strict=[i for i,x in enumerate(rows) if x['modality']=='natural_underwater']
    if len(strict)!=8:raise ValueError('Strict cohort changed')
    unknown=load_mata(mata)
    if [im.size for im in unknown]!=[(562,196),(280,104)]:raise ValueError('Control crop changed')
    all_images=images+unknown
    with patch.object(socket.socket,'connect',d._network_blocked),patch.object(socket.socket,'connect_ex',d._network_blocked),patch.object(socket,'create_connection',d._network_blocked):
        import torch
        import transformers
        import safetensors
        if (torch.__version__,transformers.__version__,safetensors.__version__)!=('2.6.0+cpu','4.48.3','0.5.3'):
            raise ValueError('Frozen CPU runtime mismatch')
        d.configure_cpu_threads(torch)
        model=h.load_backbone_bytes((runtime/'model.safetensors').read_bytes(),(runtime/'config.json').read_bytes())
        vecs={}
        for name,gains in GAINS.items():
            transformed=[perturb(im,gains) for im in all_images]
            vecs[name]={method:[d._dino_descriptor(model,preprocess(im,method)) for im in transformed] for method in METHODS}
    usable=[i for i,x in enumerate(rows) if x['photo_credit'] is not None and 'estape' not in source_credit(x['photo_credit'])]
    if len(usable)!=14:raise ValueError('Control credit filter changed')
    contrasts=[]
    for i in range(14,16):
        names={method:{g:rows[rank(vecs[g][method][i],vecs['neutral'][method],rows,usable)]['taxon']['name'] for g in GAINS}
               for method in METHODS}
        contrasts.append(dict(nominal_top_labels=names,stable_label_across_gains={method:len(set(labels.values()))==1 for method,labels in names.items()},status='abstain',confidence=None))
    return dict(schema='finder-dino-colour-gain-replay-v1',plan_sha256=PLAN,registry_sha256=REG,
                mata_archive_sha256=MATA,held_assets_not_decoded=len(closure),source_groups_for_unknown=1,
                cohorts={'historical_mixed_gallery':summarize(rows,all_rows,vecs,list(range(14))),
                         'strict_natural_only':summarize(rows,all_rows,vecs,strict)},
                unknown_nominal_contrasts=contrasts,accepted_species_identifications=0,
                original_physical_colour_certified=False,independent_accuracy=False,training_performed=False,model_eligible=False)


if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('Usage: script bank_folder plan mata_archive runtime')
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
