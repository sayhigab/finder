"""Frozen generic fish localization on new CoralscapesV2 validation clips."""
import argparse
from collections import Counter, defaultdict
import hashlib
import io
import json
from pathlib import Path
import socket
import statistics
import time
from unittest.mock import patch

import numpy as np
from PIL import Image
import afsc_megafish_retrospective as m
import acanthurus_megafish_focal_dev as focal
from finder_audit import naso_field_views as private

PLAN='718c4c02ab296b521f314bf2cc9954087c4e768f70d78a4074fbe494c2551b2c'
ACQUISITION='1ec5783cbc1df6cd5dcc53318397aff34e309f69863373d9ea9ca235f3217ffd'
REV='7adf51d7a4e9e62c0f8913977f17d5fc3a0e38a4'
MODES=('full','tiles')


def pinned(fd,name,digest,limit=12_000_000):
    raw=private._private_read(fd,name,limit,'public-source benchmark artifact')
    if hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError('Artifact checksum changed')
    return raw


def load_asset(fd,entry,index,kind):
    ext,form=('jpg','JPEG') if kind=='image' else ('png','PNG')
    if entry['file']!=f'{index}-{kind}.{ext}':raise ValueError('Asset binding changed')
    raw=pinned(fd,entry['file'],entry['sha256'])
    if len(raw)!=entry['bytes']:raise ValueError('Asset size changed')
    with Image.open(io.BytesIO(raw)) as im:
        if im.size!=(2048,1024) or im.format!=form or im.mode!=('RGB' if kind=='image' else 'I;16'):
            raise ValueError('Unexpected source rendition')
        return im.copy()


def references(mask,scale=640/2048):
    a=np.asarray(mask)
    if a.ndim!=2 or a.dtype!=np.uint16:
        raise ValueError('Require lossless uint16 mask')
    ids=np.unique(a)
    if any(not(0<=i<=95 or 50000<=i<52000) for i in ids):
        raise ValueError('Unexpected instance encoding')
    result={}
    for i in ids[(ids>=50000)&(ids<52000)]:
        y,x=np.where(a==i)
        box=(int(x.min()),int(y.min()),int(x.max())+1,int(y.max())+1)
        area=(box[2]-box[0])*(box[3]-box[1])*scale**2
        size='small' if area<32**2 else ('medium' if area<96**2 else 'large')
        result[int(i)]=(box,size)
    return result,int(np.count_nonzero(a==25))


def match(detections,ref):
    """Greedy one-to-one matching by confidence, tie reference ID."""
    unmatched=set(ref); matched=set()
    for score,index,box in sorted(detections,key=lambda r:(-r[0],r[1])):
        if not unmatched:break
        best=min(unmatched,key=lambda i:(-m.intersection_over_union(box,ref[i][0]),i))
        if m.intersection_over_union(box,ref[best][0])>=.5:
            unmatched.remove(best);matched.add(best)
    return matched


def describe(detections,ref,sem):
    hits=match(detections,ref); detected=bool(detections); present=bool(ref)
    c=Counter(images=1,images_detected=int(detected),predicted_boxes=len(detections),
              reference_instances=len(ref),matched_instances=len(hits),
              unmatched_boxes=len(detections)-len(hits),unmatched_instances=len(ref)-len(hits),
              with_uninstanced_semantic_fish=int(sem>0),uninstanced_semantic_fish_pixels=sem)
    if present:
        c.update(positive_images=1,positive_detected=int(detected),positive_with_match=int(bool(hits)))
    elif sem==0:
        c.update(zero_fish_annotation_images=1,zero_fish_annotation_detected=int(detected))
    else:
        c.update(ambiguous_noninstance_images=1,ambiguous_detected=int(detected))
    for i,(_,size) in ref.items():
        c['reference_'+size]+=1;c['matched_'+size]+=int(i in hits)
    return c


def offline(*_a,**_k):raise RuntimeError('Offline inference only')


def run(root,graph,acquisition_sha):
    if acquisition_sha!=ACQUISITION:raise ValueError('Frozen acquisition pin changed')
    total={mode:Counter() for mode in MODES}
    sites={mode:defaultdict(Counter) for mode in MODES}
    timing={mode:[] for mode in MODES}
    with private._root_fd(root) as fd:
        plan=json.loads(pinned(fd,'plan.json',PLAN)); acquired=json.loads(pinned(fd,'media.json',acquisition_sha))
        rows=plan['rows']
        if (plan['source_revision']!=REV or plan['source_split']!='instances/validation' or len(rows)!=len(acquired) or len(rows)!=20 or
           len({r['stem'].rsplit('_',1)[0] for r in rows})!=20 or sorted(Counter(r['site'] for r in rows).values())!=[4,8,8]):
            raise ValueError('Protocol or support changed')
        with patch.object(socket.socket,'connect',offline),patch.object(socket.socket,'connect_ex',offline),patch.object(socket,'create_connection',offline):
            session=m.build_session(graph)
            for row,record in zip(rows,acquired):
                i=row['index']
                if i!=record['index']:raise ValueError('Acquisition row mismatch')
                image=load_asset(fd,record['image'],i,'image')
                ref,sem=references(load_asset(fd,record['instance_ids'],i,'instance_ids'))
                w,h=image.size
                for mode,rects in [('full',[(0,0,w,h)]),('tiles',focal.tile_rectangles(w,h))]:
                    tick=time.perf_counter()
                    out=[focal.infer_rect(session,image,rect) for rect in rects]
                    detections=out[0] if mode=='full' else focal.merge_detections(out)
                    timing[mode].append(time.perf_counter()-tick)
                    d=describe(detections,ref,sem);total[mode].update(d);sites[mode][row['site']].update(d)
    modes={}
    for mode in MODES:
        c=total[mode]; modes[mode]={'counts':dict(c),'anonymous_site_counts':sorted((dict(d) for d in sites[mode].values()),key=lambda d:(d['images'],d['reference_instances'])),
           'matched_reference_fraction':c['matched_instances']/c['reference_instances'] if c['reference_instances'] else None,
           'source_annotation_presence_balanced_accuracy':.5*(c['positive_detected']/c['positive_images']+1-c['zero_fish_annotation_detected']/c['zero_fish_annotation_images']) if c['positive_images'] and c['zero_fish_annotation_images'] else None,
           'median_cpu_seconds':round(statistics.median(timing[mode]),6)}
    return {'schema':'finder-coralscapes-megafish-technical-v1','plan_sha256':PLAN,'media_manifest_sha256':acquisition_sha,'model_sha256':m.GRAPH,'revision':REV,'images':20,'distinct_clip_prefixes':20,'site_proxy_groups':3,'mode_results':modes,'scientific_scope':'generic technical development, not species recognition or pretraining-independent validation'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True,type=Path);parser.add_argument('--graph',required=True,type=Path);parser.add_argument('--acquisition-sha',required=True)
    args=parser.parse_args(); print(json.dumps(run(args.root,args.graph,args.acquisition_sha),sort_keys=True,indent=2))
