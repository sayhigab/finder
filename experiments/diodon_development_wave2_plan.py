"""Freeze six new exploratory candidates using positive modality metadata.

Choose one per species in each of three shared coarse cells, no replacement
after pixels. Exclude every wave1 observer, and maintain broad prospective
capacity. Positive annotations/text are a triage proxy, not field truth.
"""
import argparse
from itertools import combinations
import json
import os
import hashlib
from pathlib import Path
import sys
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_development_intake_plan as first
from experiments import diodon_development_intake_acquire as acquire
from experiments import diodon_modality_metadata_preflight as modality
from experiments import diodon_coarse_grid_preflight as grid
from experiments import diodon_cooccurrence_preflight as co
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint

SCHEMA='finder-diodon-exploratory-development-plan-v2'
MODE='alive_or_text_positive'

def scan(cell,size,order,get=pair.fetch):
    rows={};metadata={};flags={};expected=None;last=None
    for page in range(1,pair.MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=pair.MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):raise ValueError('unstable source')
        expected=n
        for raw in rs:
            row,_=pair.project(cell,raw);oid=row[0]
            if oid in rows or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):raise ValueError('unordered source')
            rows[oid]=row;metadata[oid]=(bool(set(raw.get('place_ids') or [])&grid.AU),grid.grid(raw,30,15),first.photo_info(raw,row))
            flags[oid]=modality.signals(raw);last=oid
        if len(rows)==n:return rows,metadata,flags
        if len(rows)>n or len(rs)!=size:raise ValueError('incomplete source')
    raise ValueError('page limit')

def select(positive,broad):
    names=first.SPECIES
    cells=sorted(set(positive[names[0]])&set(positive[names[1]]),
        key=lambda c:(-min(len(positive[n][c]) for n in names),c))
    broadsets={n:{c:set(v) for c,v in broad[n].items()} for n in names}
    before=co.equal_capacity(broadsets,3,True)
    if not before['structurally_feasible']:raise ValueError('Broad prospective capacity insufficient')
    def feasible(required,used):
        if not required:return True
        gs={n+'/'+c:set(positive[n][c])-used for n,c in required}
        return joint.capacity(gs,{k:1 for k in gs})['structurally_feasible']
    for triple in combinations(cells,3):
        remaining={(n,c) for n in names for c in triple}
        chosen=[];used=set()
        if not feasible(remaining,used):continue
        while remaining:
            n,c=min(remaining,key=lambda k:(len(set(positive[k[0]][k[1]])-used),k))
            rest=remaining-{(n,c)}
            for person,p in sorted(positive[n][c].items(),key=lambda t:first.priority(t[1])):
                if person not in used and feasible(rest,used|{person}):
                    used.add(person);chosen.append({**p,'cell':c});remaining=rest;break
            else:raise ValueError('Selection feasibility disagreement')
        after=co.equal_capacity({n:{c:v-used for c,v in d.items()} for n,d in broadsets.items()},3,True)
        if after['structurally_feasible']:
            if len(chosen)!=6 or len(used)!=6 or len({r['photo'] for r in chosen})!=6:raise ValueError('Unexpected footprint')
            return sorted(chosen,key=lambda p:(p['name'],first.priority(p))),before,after
    raise ValueError('No balanced positive-proxy wave preserves prospective capacity')

def run(folder,wave1,pin):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);old=acquire.read_plan(wave1,pin)['rows']
    rows=base+ac+quality.reconstructed(folder)+[(r['observation'],r['photo'],r['observer']) for r in old]
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior lookup disagreement')
    snap={};meta={};flags={}
    for cell in pair.CELLS[:2]:
        x=scan(cell,100,'asc');y=scan(cell,50,'desc')
        if x!=y:raise ValueError('Source orders disagree')
        snap[cell[0]],meta[cell[0]],flags[cell[0]]=x
    excluded=mixed.source_groups(rows,pids,known,snap)
    full,held=first.candidates(snap,meta,excluded)
    filtered={n:{o:(au,c,photos if modality.accepted(flags[n][o],MODE) else []) for o,(au,c,photos) in d.items()} for n,d in meta.items()}
    positive,_=first.candidates(snap,filtered,excluded)
    selected,before,after=select(positive,full)
    return {'schema':SCHEMA,'usage':'exploratory development only, no training or evaluation','rows':selected,
            'modality_proxy':MODE,'wave1_plan_sha256':pin,
            'future_structural_capacity_before':before,'future_structural_capacity_after':after,
            'australia_additionally_held':held,'prior_exposure_complete':False,'pixels_fetched':False,
            'scientific_validation':False,'split_created':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    p.add_argument('--wave1-plan',type=Path,required=True);p.add_argument('--wave1-plan-sha256',required=True)
    p.add_argument('--private-output',type=Path,required=True);a=p.parse_args()
    try:
        root=a.private_output.parent
        if root.is_symlink() or root.stat().st_uid!=os.getuid() or root.stat().st_mode&0o077 or a.private_output.exists() or a.private_output.is_symlink():raise ValueError('Unsafe output')
        out=run(a.archives,a.wave1_plan,a.wave1_plan_sha256);data=(json.dumps(out,sort_keys=True,ensure_ascii=False)+'\n').encode()
        acquire.exclusive(a.private_output,data)
        print(json.dumps({'schema':SCHEMA,'planned_photos':len(out['rows']),'distinct_observers':6,'same_broad_cells':3,
              'manifest_sha256':hashlib.sha256(data).hexdigest(),'future_structural_capacity_before':out['future_structural_capacity_before'],
              'future_structural_capacity_after':out['future_structural_capacity_after'],'pixels_fetched':False,'scientific_validation':False,'split_created':False},sort_keys=True,indent=2))
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError,ImportError):
        print('Wave2 development plan blocked; no partial results or pixels.',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
