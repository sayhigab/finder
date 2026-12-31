"""Freeze an exploratory 8-photo Diodon development plan before any pixels.

The pair is not an approved replacement for Acanthurus. This only selects
nominal metadata candidates, never evaluation examples or training labels.
A private manifest preserves every proposed exposure. No scores drive choices.
"""
import argparse
import hashlib
from itertools import combinations
from collections import defaultdict
import json
import os
from pathlib import Path
import sys
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_coarse_grid_preflight as grid
from experiments import diodon_cooccurrence_preflight as co
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint
from experiments import inat_rank_group_preflight as rank
from finder_audit import api_photo_intake as intake

SCHEMA='finder-diodon-exploratory-development-plan-v1'
PER_SPECIES_PER_CELL=2
SPECIES=tuple(c[0] for c in pair.CELLS[:2])

def photo_info(raw,row):
    allowed=set(row[6]);out=[]
    for p in raw.get('photos',[]):
        if p.get('id') not in allowed:continue
        parsed=intake.photo_parts(p.get('url'))
        if parsed is None or parsed[0]!=p['id']:raise ValueError('Photo source identity conflict')
        dims=p['original_dimensions'];w=dims['width'];h=dims['height']
        original=f'https://inaturalist-open-data.s3.amazonaws.com/photos/{p["id"]}/original.{parsed[2]}'
        out.append({'observation':row[0],'observer':row[2],'name':row[1],'day':row[3],
                    'photo':p['id'],'original_url':original,'license':p['license_code'],
                    'attribution':p['attribution'],'width':w,'height':h})
    return sorted(out,key=priority)
def priority(x):
    return (-min(x['width'],x['height']),-x['width']*x['height'],x['photo'],x['observation'])

def scan(cell,size,order,get=pair.fetch):
    rows={};meta={};expected=None;last=None
    for page in range(1,pair.MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=pair.MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):
            raise ValueError('unstable population')
        expected=n
        for raw in rs:
            row,_=pair.project(cell,raw);oid=row[0]
            if oid in rows or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):
                raise ValueError('unordered source identities')
            rows[oid]=row;meta[oid]=(bool(set(raw.get('place_ids') or [])&grid.AU),grid.grid(raw,30,15),photo_info(raw,row))
            last=oid
        if len(rows)==n:return rows,meta
        if len(rows)>n or len(rs)!=size:raise ValueError('incomplete source population')
    raise ValueError('population beyond page bound')

def candidates(snapshot,metadata,excluded):
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            obs_cells[oid].add(name)
            for pid in row[5]:owners[pid].add(oid)
    collision={p for p,ids in owners.items() if len(ids)>1};ambiguous={o for o,ns in obs_cells.items() if len(ns)>1}
    hold=set()
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            if row[4] and row[6] and oid not in ambiguous and not set(row[5])&collision and metadata[name][oid][0]:hold.add(row[2])
    affected=excluded|hold
    by={n:defaultdict(dict) for n in SPECIES}
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            au,c,photos=metadata[name][oid]
            if not row[4] or not row[6] or row[2] in affected or oid in ambiguous or set(row[5])&collision or au or c is None or not photos:continue
            key=str(c);p=photos[0];old=by[name][key].get(row[2])
            if old is None or priority(p)<priority(old):by[name][key][row[2]]=p
    shared=set(by[SPECIES[0]])&set(by[SPECIES[1]])
    return {n:{c:by[n][c] for c in sorted(shared)} for n in SPECIES},len(hold-excluded)

def fill(cells,by):
    # Greedy quality order, but at every choice verify remaining required
    # slots are attainable with different observers. No automatic fallback
    # after pixels; only one frozen wave of eight planned exposures.
    counts={(n,c):PER_SPECIES_PER_CELL for n in SPECIES for c in cells};selected=[];used=set()
    def feasible(required,used):
        if not required:return True
        g={k[0]+'/'+k[1]:set(by[k[0]][k[1]])-used for k in required}
        q={k[0]+'/'+k[1]:v for k,v in required.items()}
        return joint.capacity(g,q)['structurally_feasible']
    if not feasible(counts,used):return None
    while counts:
        k=min(counts,key=lambda t:(len(set(by[t[0]][t[1]])-used),t))
        rest=dict(counts);rest[k]-=1
        if not rest[k]:del rest[k]
        for person,p in sorted(by[k[0]][k[1]].items(),key=lambda t:priority(t[1])):
            if person in used:continue
            if feasible(rest,used|{person}):
                used.add(person);selected.append({**p,'cell':k[1]});counts=rest;break
        else:raise ValueError('Feasibility disagreement')
    return selected,used

def choose(by):
    cells=sorted(set(by[SPECIES[0]])&set(by[SPECIES[1]]),key=lambda c:(-min(len(by[n][c]) for n in SPECIES),c))
    before={n:{c:set(by[n][c]) for c in cells} for n in SPECIES}
    if len(cells)<3:raise ValueError('No three shared cells for future capacity')
    original=co.equal_capacity(before,3,True)
    if not original['structurally_feasible']:raise ValueError('Future capacity not sufficient before acquisition')
    for group in combinations(cells,2):
        result=fill(group,by)
        if result is None:continue
        items,used=result
        remaining={n:{c:v-used for c,v in before[n].items()} for n in SPECIES}
        check=co.equal_capacity(remaining,3,True)
        if check['structurally_feasible']:
            if len(items)!=8 or len(used)!=8 or len({r['photo'] for r in items})!=8:raise ValueError('Unexpected development footprint')
            # Order only by nominal species and selected image quality, with
            # private cell grouping. Later visual review uses anonymized IDs.
            return sorted(items,key=lambda p:(p['name'],priority(p))),original,check
    raise ValueError('No equal development pair leaves future capacity')

def run(folder):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);rows=base+ac+quality.reconstructed(folder)
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior source lookup mismatch')
    snapshot={};meta={}
    for cell in pair.CELLS[:2]:
        one=scan(cell,100,'asc');two=scan(cell,50,'desc')
        if one!=two:raise ValueError('Independent source orders disagree')
        snapshot[cell[0]],meta[cell[0]]=one
    excluded=mixed.source_groups(rows,pids,known,snapshot)
    by,held=candidates(snapshot,meta,excluded)
    selected,before,after=choose(by)
    return {'schema':SCHEMA,'usage':'exploratory development only, no training or evaluation',
            'rows':selected,'future_structural_capacity_before':before,'future_structural_capacity_after':after,
            'australia_additionally_held':held,'prior_exposure_complete':False,'pixels_fetched':False,
            'scientific_validation':False,'split_created':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    p.add_argument('--private-output',type=Path,required=True);a=p.parse_args()
    try:
        if a.private_output.exists() or a.private_output.is_symlink() or (a.private_output.parent.is_symlink() or a.private_output.parent.stat().st_uid!=os.getuid()
                                or a.private_output.parent.stat().st_mode & 0o077):
            raise ValueError('Private output already exists or parent not private')
        out=run(a.archives);data=(json.dumps(out,sort_keys=True,ensure_ascii=False)+'\n').encode()
        fd=os.open(a.private_output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:f.write(data)
        print(json.dumps({'schema':SCHEMA,'planned_photos':len(out['rows']),'distinct_observers':len({r['observer'] for r in out['rows']}),
            'species_count':len({r['name'] for r in out['rows']}),'same_broad_cells':len({r['cell'] for r in out['rows']}),
            'manifest_sha256':hashlib.sha256(data).hexdigest(),'future_structural_capacity_before':out['future_structural_capacity_before'],
            'future_structural_capacity_after':out['future_structural_capacity_after'],'pixels_fetched':False,'scientific_validation':False,'split_created':False},sort_keys=True,indent=2))
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError,ImportError):
        print('Development intake plan incomplete; no partial results.',file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
