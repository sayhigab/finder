"""Coarsen public observation geometry immediately; compare equal marginals.

No raw coordinates, identifiers, split assignment or photos are emitted.
Fixed grids avoid arbitrary omissions of countries but do not establish
biological capture independence or geography transfer.
"""
import argparse
import json
import math
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
import sys
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_cooccurrence_preflight as co
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint

GRIDS=((60,30),(30,15))
AU={6744,6825}

def grid(row,dx,dy):
    # Exact public coordinate is used only to derive the coarse integer cell;
    # obscured/private or uncertain geometry is excluded, never inferred.
    if row.get('obscured') is not False or row.get('geoprivacy') not in (None,'open') or row.get('taxon_geoprivacy') not in (None,'open'):
        return None
    geo=row.get('geojson') or {};coords=geo.get('coordinates')
    if geo.get('type')!='Point' or not isinstance(coords,list) or len(coords)!=2:return None
    lon,lat=coords
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in coords) or not -180<=lon<=180 or not -90<=lat<=90:return None
    # Exclude points within 0.1 degrees of fixed grid boundaries if position
    # uncertainty may span cells; use explicit public positional accuracy
    # if available, and a conservative minimum 0.1-degree margin.
    accuracy=row.get('positional_accuracy')
    if accuracy is not None and (type(accuracy) not in (int,float) or not math.isfinite(accuracy) or accuracy<0 or accuracy>10000):return None
    margin=.1
    if accuracy is not None:
        margin=max(margin,accuracy/111000/max(.1,math.cos(math.radians(lat))))
    x=(lon+180)%360;y=lat+90
    if min(x%dx,dx-x%dx,y%dy,dy-y%dy)<margin:return None
    return (int(x//dx),int(y//dy))

def scan(cell,size,order,get=pair.fetch):
    records={};cells={};expected=None;last=None
    for page in range(1,pair.MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=pair.MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):raise ValueError('unstable population')
        expected=n
        for raw in rs:
            row,_=pair.project(cell,raw);oid=row[0]
            if oid in records or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):raise ValueError('unordered source identities')
            records[oid]=row
            cells[oid]=(bool(set(raw.get('place_ids') or [])&AU),tuple(grid(raw,*g) for g in GRIDS))
            last=oid
        if len(records)==n:return records,cells
        if len(records)>n or len(rs)!=size:raise ValueError('incomplete source metadata')
    raise ValueError('page bound exceeded')

def summarize(snapshot,grids,excluded):
    g,_,pc,oc=joint.groups(snapshot)
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            obs_cells[oid].add(n)
            for pid in row[5]:owners[pid].add(oid)
    collision={p for p,ids in owners.items() if len(ids)>1};ambiguous={o for o,ns in obs_cells.items() if len(ns)>1}
    names=sorted(snapshot);hold=set()
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            if row[4] and row[6] and oid not in ambiguous and not set(row[5])&collision and grids[n][oid][0]:hold.add(row[2])
    affected=excluded|hold;results={}
    for i,(dx,dy) in enumerate(GRIDS):
        per={n:defaultdict(set) for n in names}
        for n,recs in snapshot.items():
            for oid,row in recs.items():
                c=grids[n][oid][1][i]
                if not row[4] or not row[6] or row[2] in affected or oid in ambiguous or set(row[5])&collision or c is None:continue
                per[n][str(c)].add(row[2])
        shared=set(per[names[0]])&set(per[names[1]])
        # Cells with one class alone are inherently unusable for exact balance.
        # Only counts are emitted, never grid IDs or sample locations.
        balanced={n:{k:per[n][k] for k in sorted(shared)} for n in names}
        info={'occupied_cells_per_species':{n:len(per[n]) for n in names},
              'shared_cell_count':len(shared),'observer_proxies_in_shared_cells_per_species':{n:len(set().union(*balanced[n].values())) for n in names}}
        if shared:
            info['balanced_pooled']=co.equal_capacity(balanced)
            info['balanced_two_cells_both_roles']=co.equal_capacity(balanced,2,True) if len(shared)>=2 else None
            info['balanced_three_cells_both_roles']=co.equal_capacity(balanced,3,True) if len(shared)>=3 else None
        else:
            info.update(balanced_pooled={'slots':60,'maximum_matched':0,'structurally_feasible':False},balanced_two_cells_both_roles=None,balanced_three_cells_both_roles=None)
        results[f'{dx}x{dy}_degrees']=info
    return {'schema':'finder-diodon-coarse-grid-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'prior_groups_removed':len(set().union(*g.values())&excluded),'australia_groups_additionally_held':len(hold-excluded),
            'photo_collisions':pc,'observation_collisions':oc,'grid_designs':results,
            'metadata_only':True,'pixels_fetched':False,'split_created':False,
            'scientific_validation':False,'geographic_transfer_test':False,'prior_exposure_complete':False}

def run(folder):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);rows=base+ac+quality.reconstructed(folder)
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior source orders disagree')
    snap={};grids={}
    for cell in pair.CELLS[:2]:
        one=scan(cell,100,'asc');two=scan(cell,50,'desc')
        if one!=two:raise ValueError('Diodon metadata orders disagree')
        snap[cell[0]],grids[cell[0]]=one
    excluded=mixed.source_groups(rows,pids,known,snap)
    return summarize(snap,grids,excluded)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args().archives)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError,ImportError):
        print('Grid preflight incomplete; no partial result.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
