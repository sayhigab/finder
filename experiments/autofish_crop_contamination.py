"""Audit box-only inclusion against source instance polygons, no ML or image pixels."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import cv2
import numpy as np

PLAN='46ec2a61e7e81339adca932a026576faae5a86b6558d186af8b483812df2897d'
ANNOT='c2302e4dc71cbb92197cd6198a32dcc4ca6a430f9dd5a74c38826785c5ca97d1'
META='dae5e2da6b92e921a2641b048506fa95f267fc4fa075734cdaa9804badd4754a'
HELD={10,14,20,21,22}
EXCLUDED_GROUPS={5,22}
METHODS=('A_box','B_center60','C_remove_rival_boxes','D_oracle_mask')
METRICS=('retention','rival_exclusive_fraction','shared_fraction','qualifies','empty','no_target')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def bounds(box,w,h):
    x,y,bw,bh=box
    if not all(math.isfinite(v) for v in box) or bw<=0 or bh<=0:
        raise ValueError('Degenerate bbox')
    return max(0,math.floor(x)),max(0,math.floor(y)),min(w,math.ceil(x+bw)),min(h,math.ceil(y+bh))


def subregion(box,roi):
    x0,y0,x1,y1=box;rx0,ry0,rx1,ry1=roi
    return slice(max(0,y0-ry0),max(0,min(ry1,y1)-ry0)),slice(max(0,x0-rx0),max(0,min(rx1,x1)-rx0))


def slice_box(box):
    x0,y0,x1,y1=box
    return slice(y0,y1),slice(x0,x1)


def raster(annotation,w,h):
    box=bounds(annotation['bbox'],w,h)
    polys=[]
    for raw in annotation['segmentation']:
        if len(raw)<6 or len(raw)%2:
            raise ValueError('Malformed polygon')
        raw=np.asarray(raw,dtype=np.float64).reshape(-1,2)
        if not np.isfinite(raw).all() or np.any(raw<0) or np.any(raw[:,0]>w) or np.any(raw[:,1]>h):
            raise ValueError('Vertex out of frame')
        polys.append(np.rint(raw).astype(np.int32))
    if not polys:
        raise ValueError('Missing polygon')
    allpoints=np.concatenate(polys)
    lo=allpoints.min(axis=0);hi=allpoints.max(axis=0)
    roi=(min(box[0],int(lo[0])),min(box[1],int(lo[1])),
         min(w,max(box[2],int(hi[0])+1)),min(h,max(box[3],int(hi[1])+1)))
    x0,y0,x1,y1=roi
    if x1<=x0 or y1<=y0: raise ValueError('Empty ROI')
    mask=np.zeros((y1-y0,x1-x0),np.uint8)
    delta=np.array([x0,y0],np.int32)
    # Fill fragments separately to preserve their union, never even-odd XOR.
    for poly in polys:
        cv2.fillPoly(mask,[poly-delta],1,lineType=cv2.LINE_8)
    if not mask.any(): raise ValueError('Empty polygon')
    return box,roi,mask.astype(bool)


def measure(inc,target,other):
    n=int(np.count_nonzero(target))
    retained=int(np.count_nonzero(inc&target))
    rival=int(np.count_nonzero(inc&other&~target))
    shared=int(np.count_nonzero(inc&other&target))
    retention=retained/n
    leak=rival/(retained+rival) if retained+rival else 0.
    ambiguous=shared/retained if retained else 0.
    empty=not bool(inc.any())
    qualifies=retained>0 and retention>=.8 and leak<=.05 and ambiguous<=.05
    return dict(retention=retention,rival_exclusive_fraction=leak,shared_fraction=ambiguous,
                qualifies=int(qualifies),empty=int(empty),no_target=int(retained==0))


def compare_scene(annotations,w,h):
    if len(annotations)>254:
        raise ValueError('Too many masks for counter')
    pieces=[raster(a,w,h) for a in annotations]
    mask_counts=np.zeros((h,w),np.uint8)
    box_counts=np.zeros((h,w),np.uint8)
    for box,roi,mask in pieces:
        mask_counts[slice_box(roi)]+=mask
        box_counts[slice_box(box)]+=1
    results=[]
    for a,(box,roi,target) in zip(annotations,pieces):
        local=mask_counts[slice_box(roi)]
        if np.any(local<target): raise ValueError('Mask construction bug')
        other=local>target
        A=np.zeros_like(target)
        A[subregion(box,roi)]=True
        x0,y0,x1,y1=box
        dx=(x1-x0)*.2;dy=(y1-y0)*.2
        center=(math.ceil(x0+dx),math.ceil(y0+dy),math.floor(x1-dx),math.floor(y1-dy))
        B=np.zeros_like(target)
        B[subregion(center,roi)]=True
        C=A&(box_counts[slice_box(roi)]==1)
        D=target
        scores={name:measure(inc,target,other) for name,inc in zip(METHODS,(A,B,C,D))}
        results.append((a,scores,abs(int(target.sum())-a['area'])/a['area']))
    return results


def summarize(rows):
    if not rows: raise ValueError('Empty cohort')
    per_fish=defaultdict(list)
    groups=defaultdict(list)
    for group,fish,scores in rows:
        per_fish[(group,fish)].append(scores)
    by_id={}
    for (g,f),scores in per_fish.items():
        m={method:{k:sum(s[method][k] for s in scores)/len(scores) for k in METRICS} for method in METHODS}
        by_id[(g,f)]=m
        groups[g].append(m)
    def mean(vals,method,k):
        return sum(v[method][k] for v in vals)/len(vals)
    out={}
    for method in METHODS:
        out[method]={k:round(mean(list(by_id.values()),method,k),8) for k in METRICS}
        out[method]['qualifies_appearances']=sum(s[method]['qualifies'] for _,_,s in rows)
        out[method]['empty_appearances']=sum(s[method]['empty'] for _,_,s in rows)
        out[method]['no_target_appearances']=sum(s[method]['no_target'] for _,_,s in rows)
        for k in ('retention','rival_exclusive_fraction','qualifies'):
            vals=[mean(v,method,k) for v in groups.values()]
            out[method]['group_mean_'+k+'_range']=[round(min(vals),8),round(max(vals),8)]
    return dict(appearances=len(rows),individual_ids=len(by_id),groups=len(groups),methods=out)


def run(annot,meta,plan):
    if (sha(annot),sha(meta),sha(plan))!=(ANNOT,META,PLAN):
        raise ValueError('Source or plan pin changed')
    d=json.loads(annot.read_text())
    images={i['id']:i for i in d['images']}
    cats={c['id']:c['name'] for c in d['categories']}
    if (len(images),len(d['annotations']),len(cats))!=(1500,18158,7):
        raise ValueError('Source inventory differs')
    by_image=defaultdict(list);fish_groups=defaultdict(set);fish_class={};ids=set();pairs=set()
    for a in d['annotations']:
        if a['id'] in ids or (a['image_id'],a['fish_id']) in pairs or a['iscrowd']!=0:
            raise ValueError('Duplicate or crowd annotation')
        if a['category_id'] not in cats or not isinstance(a['area'],(int,float)) or a['area']<=0:
            raise ValueError('Invalid annotation')
        ids.add(a['id']);pairs.add((a['image_id'],a['fish_id']))
        g=images[a['image_id']]['group'];f=a['fish_id']
        fish_groups[f].add(g)
        if fish_class.setdefault(f,a['category_id'])!=a['category_id']:
            raise ValueError('Fish class conflict')
        by_image[a['image_id']].append(a)
    if len(fish_groups)!=454: raise ValueError('Fish inventory differs')
    conflicts=[v for v in fish_groups.values() if len(v)>1]
    if len(conflicts)!=1 or conflicts[0]!=EXCLUDED_GROUPS:
        raise ValueError('Pinned source conflict changed')
    with meta.open(newline='') as f:
        reader=csv.DictReader(f)
        metadata={}
        for m in reader:
            if m['file_name'] in metadata: raise ValueError('Duplicate metadata')
            metadata[m['file_name']]=m
    if set(metadata)!={i['file_name'] for i in images.values()}:
        raise ValueError('Metadata/image inventory differs')
    rows=defaultdict(list);scenes=Counter();area_devs=[];meta_mismatch=Counter();group_frames=defaultdict(set);excluded=Counter()
    for image_id,i in sorted(images.items()):
        match=re.fullmatch(r'group_(\d{2})/(\d{5})\.png',i['file_name'])
        if not match or int(match[1])!=i['group'] or not 1<=int(match[2])<=60:
            raise ValueError('Unexpected group/frame')
        g=i['group'];frame=int(match[2]);group_frames[g].add(frame)
        w,h=i['width'],i['height']
        if (w,h)!=(2464,2056): raise ValueError('Unexpected image dimensions')
        cohort='separated' if frame<=40 else 'touching'
        split='author_test' if g in HELD else 'author_other'
        keys=('all_'+cohort,split+'_'+cohort)
        ann=by_image[image_id];m=metadata[i['file_name']]
        counts=Counter(cats[a['category_id']] for a in ann)
        if len(ann)!=int(m['total_fish']): meta_mismatch['total_fish']+=1
        if any(counts[cat]!=int(m[cat]) for cat in cats.values()): meta_mismatch['class_counts']+=1
        if g in EXCLUDED_GROUPS:
            excluded['scenes']+=1;excluded['annotations']+=len(ann)
            continue
        for k in keys: scenes[k]+=1
        for a,scores,dev in compare_scene(ann,w,h):
            area_devs.append(dev)
            for k in keys: rows[k].append((g,a['fish_id'],scores))
    if len(group_frames)!=25 or any(len(v)!=60 for v in group_frames.values()):
        raise ValueError('Group frame count differs')
    return dict(schema='finder-autofish-crop-contamination-v1',annotation_sha256=ANNOT,metadata_sha256=META,plan_sha256=PLAN,
                images=len(images),annotations=len(ids),individual_ids=len(fish_groups),groups=len(group_frames),categories=len(cats),
                conflicting_individual_ids=len(conflicts),excluded_groups=len(EXCLUDED_GROUPS),excluded=dict(excluded),
                multi_fragment_annotations=sum(len(a['segmentation'])>1 for a in d['annotations']),
                metadata_mismatch=dict(meta_mismatch),raster_area_relative_deviation_median=round(float(np.median(area_devs)),8),
                raster_area_relative_deviation_max=round(max(area_devs),8),
                raster_area_relative_deviation_gt_05=sum(v>.05 for v in area_devs),
                cohorts={k:dict(scenes=scenes[k],**summarize(v)) for k,v in sorted(rows.items())},
                photos_read=False,model_eligible=False,training_performed=False,species_accuracy=False)


if __name__=='__main__':
    if len(sys.argv)!=4: raise SystemExit('Usage: script annotations.json metadata.csv plan')
    print(json.dumps(run(*(Path(p) for p in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
