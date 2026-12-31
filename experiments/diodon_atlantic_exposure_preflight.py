"""Diodon pair: test western Atlantic place coverage and known prior exposure.

Fixed place groups from the official iNaturalist places search, not model
predictions. They are a limited geography proxy, not the entire Atlantic.
No image downloads, observer identities, region-specific diagnosis or split.
"""
import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sys
from experiments import coastal_species_pair_preflight as pair
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint

PLACES={'FL':{21},'Bahamas':{7313},'Bermuda':{8638},'PR':{6848},'ABC':{10408,8360,8359},'BR':{6878}}
NORTH={'FL','Bahamas','Bermuda'}
SOUTH={'PR','ABC'}

def scan(cell,size,order,get=pair.fetch,places_map=None):
    places_map=PLACES if places_map is None else places_map
    groups={};out={};expected=None;last=None
    for page in range(1,pair.MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=pair.MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):raise ValueError('unstable population')
        expected=n
        for raw in rs:
            row,_=pair.project(cell,raw);oid=row[0]
            if oid in out or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):raise ValueError('unordered source identity')
            places=set(raw.get('place_ids') or []);labels=tuple(k for k,v in places_map.items() if places&v)
            out[oid]=row;groups[oid]=labels;last=oid
        if len(out)==n:return out,groups
        if len(out)>n or len(rs)!=size:raise ValueError('incomplete source metadata')
    raise ValueError('page budget exceeded')

def summarize(snapshot,regions,excluded):
    g,_,pc,oc=joint.groups(snapshot)
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            obs_cells[oid].add(name)
            for pid in row[5]:owners[pid].add(oid)
    collision={p for p,o in owners.items() if len(o)>1}
    ambiguous={o for o,ns in obs_cells.items() if len(ns)>1}
    per={name:{p:set() for p in PLACES} for name in snapshot}
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            labels=regions[name][oid]
            if not row[4] or not row[6] or row[2] in excluded or oid in ambiguous or set(row[5])&collision or len(labels)!=1:continue
            per[name][labels[0]].add(row[2])
    unrestricted={name:gs-excluded for name,gs in g.items()}
    atlantic={name:set().union(*d.values()) for name,d in per.items()}
    atlantic_no_br={name:set().union(*(d[p] for p in d if p!='BR')) for name,d in per.items()}
    quota={name:30 for name in g}
    # Each species and each role must contain ≥3 northern and ≥3
    # southern groups; other slots can be any non-BR selected place.
    mixed_groups={};mixed_quota={}
    for name,d in per.items():
        north=set().union(*(d[k] for k in NORTH))
        south=set().union(*(d[k] for k in SOUTH))
        for role,n in (('calibration',10),('test',20)):
            for tag,gs,q in (('north',north,3),('south',south,3),('flex',atlantic_no_br[name],n-6)):
                k=name+'/'+role+'/'+tag;mixed_groups[k]=gs;mixed_quota[k]=q
    return {'schema':'finder-diodon-atlantic-exposure-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'known_prior_observer_groups_excluded_from_global_pair':len(set().union(*g.values())&excluded),
            'known_prior_global_pair_exclusion_complete':False,'verified_place_ids':{p:sorted(v) for p,v in PLACES.items()},
            'observer_proxies_by_place':{n:{p:len(gs) for p,gs in d.items()} for n,d in per.items()},
            'global_before':joint.capacity(g,quota),'global_after_known_exclusion':joint.capacity(unrestricted,quota),
            'selected_atlantic_places_after_exclusion':joint.capacity(atlantic,quota),
            'selected_atlantic_places_without_BR_after_exclusion':joint.capacity(atlantic_no_br,quota),
            'selected_atlantic_north_south_mixed_each_role_after_exclusion':mixed.capacity(mixed_groups,mixed_quota),
            'photo_id_collisions':pc,'observation_id_collisions':oc,'metadata_only':True,'pixels_fetched':False,
            'split_created':False,'capture_independence_certified':False,'geographic_transfer_test':False,'scientific_validation':False}
    
def run(folder):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);rows=base+ac+quality.reconstructed(folder)
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior source lookup orders disagree')
    snap={};regions={}
    for cell in pair.CELLS[:2]:
        one=scan(cell,100,'asc');two=scan(cell,50,'desc')
        if one!=two:raise ValueError('Diodon metadata orders disagree')
        snap[cell[0]],regions[cell[0]]=one
    excluded=mixed.source_groups(rows,pids,known,snap)
    return summarize(snap,regions,excluded)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args().archives)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Diodon geographic/exposure preflight incomplete; no partial results.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
