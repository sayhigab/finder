"""Compare equal geographic representations without choosing a split or pixels.

Fixed broad public place proxies. All Australian observations are held due
to conflicting modern holocanthus/bocagei concepts. This is not a taxonomic
exclusion, a geographic diagnosis, or a geographic transfer test.
"""
import argparse
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import sys
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_atlantic_exposure_preflight as atl
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint

PLACES={'HI':{11},'PH':{6873},'ID':{6966},'JP':{6737},'FP':{6748},
        'TW':{7887,7888},'MV':{8425},'WesternAtlantic':set().union(*atl.PLACES.values()),
        'AU_hold':{6744,6825}}
ROLES={'calibration':10,'test':20}

def equal_capacity(per,minimum_regions=0,require_both_roles=False):
    """Maximize filled slots under equal species/region/role marginals.

    Only an optimal, checked integer solution yields an aggregate. Observer
    assignment variables are transient and never output. Requires SciPy MILP.
    """
    import numpy as np
    from scipy.optimize import milp, Bounds, LinearConstraint
    from scipy.sparse import coo_matrix
    names=sorted(per);regions=sorted(next(iter(per.values())))
    if len(names)!=2 or not regions or set(per[names[0]])!=set(per[names[1]]) or not 0<=minimum_regions<=len(regions):
        raise ValueError('Invalid pair design')
    people=set().union(*(g for n in names for g in per[n].values()))
    cols=[];indices=defaultdict(list);obs=defaultdict(list)
    for n in names:
        for reg in regions:
            for role in ROLES:
                for person in sorted(per[n][reg]):
                    j=len(cols);cols.append((n,reg,role,person));indices[n,reg,role].append(j);obs[person].append(j)
    active={reg:len(cols)+i for i,reg in enumerate(regions)}
    count=len(cols)+len(regions);rows=[];lower=[];upper=[];rr=[];cc=[];vv=[]
    def add(terms,lo,hi):
        i=len(rows);terms=list(terms);rows.append(terms);lower.append(lo);upper.append(hi)
        for j,v in terms:
            rr.append(i);cc.append(j);vv.append(v)
    for person,js in obs.items():add(((j,1) for j in js),0,1)
    for n in names:
        for role,limit in ROLES.items():
            add(((j,1) for reg in regions for j in indices[n,reg,role]),0,limit)
    for reg in regions:
        y=active[reg]
        for role,limit in ROLES.items():
            js=indices[names[0],reg,role];ks=indices[names[1],reg,role]
            add([(j,1) for j in js]+[(j,-1) for j in ks],0,0)
            add([(j,1) for j in js]+[(y,-limit)],-limit,0)
            if require_both_roles:add([(j,1) for j in js]+[(y,-1)],0,limit)
        if not require_both_roles:
            add([(j,1) for role in ROLES for j in indices[names[0],reg,role]]+[(y,-1)],0,30)
    add(((j,1) for j in active.values()),minimum_regions,len(regions))
    cost=np.zeros(count);cost[:len(cols)]=-1
    matrix=coo_matrix((vv,(rr,cc)),shape=(len(rows),count)).tocsc()
    res=milp(cost,integrality=np.ones(count),bounds=Bounds(0,1),
             constraints=LinearConstraint(matrix,np.array(lower),np.array(upper)),
             options={'time_limit':45,'mip_rel_gap':0})
    if res.status==2:
        return {'slots':60,'structurally_feasible':False,'minimum_region_condition_infeasible':True,'maximum_matched':None}
    if res.status!=0 or res.x is None:raise ValueError('Solver did not certify optimality')
    x=np.rint(res.x).astype(int)
    if not np.allclose(res.x,x,atol=1e-7) or np.any(x<0) or np.any(x>1):raise ValueError('Fractional solver answer')
    lhs=matrix@x
    if np.any(lhs<np.array(lower)) or np.any(lhs>np.array(upper)):raise ValueError('Incorrect solver answer')
    total=int(x[:len(cols)].sum())
    if total!=round(-res.fun) or total%2:raise ValueError('Objective mismatch')
    return {'slots':60,'maximum_matched':total,'structurally_feasible':total==60,
            'minimum_region_condition_infeasible':False,'minimum_regions':minimum_regions,
            'require_both_roles':require_both_roles,'observer_proxy_population':len(people),
            'equal_per_species_per_place_per_role':True}

def summarize(snapshot,regions,excluded):
    g,_,pc,oc=joint.groups(snapshot)
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for name,recs in snapshot.items():
        for oid,row in recs.items():
            obs_cells[oid].add(name)
            for pid in row[5]:owners[pid].add(oid)
    collision={p for p,ids in owners.items() if len(ids)>1};ambiguous={o for o,ns in obs_cells.items() if len(ns)>1}
    names=sorted(snapshot);per={n:{k:set() for k in PLACES if k!='AU_hold'} for n in names}
    hold=set()
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            if row[4] and row[6] and oid not in ambiguous and not set(row[5])&collision and 'AU_hold' in regions[n][oid]:
                hold.add(row[2])
    affected=excluded|hold
    unrestricted={n:g[n]-affected for n in names}
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            labs=regions[n][oid]
            if not row[4] or not row[6] or row[2] in affected or oid in ambiguous or set(row[5])&collision or len(labs)!=1 or labs[0]=='AU_hold':continue
            per[n][labs[0]].add(row[2])
    pooled={n:set().union(*per[n].values()) for n in names}
    quota={n:30 for n in names}
    return {'schema':'finder-diodon-cooccurrence-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'selected_place_ids':{k:sorted(v) for k,v in PLACES.items()},
            'prior_groups_removed':len(set().union(*g.values())&excluded),
            'australia_observer_groups_additionally_held':len(hold-excluded),
            'observer_proxies_by_place':{n:{k:len(v) for k,v in d.items()} for n,d in per.items()},
            'global_nonheld':joint.capacity(unrestricted,quota),'selected_unbalanced':joint.capacity(pooled,quota),
            'selected_exact_balanced':equal_capacity(per),
            'selected_exact_balanced_two_regions_both_roles':equal_capacity(per,2,True),
            'selected_exact_balanced_three_regions_both_roles':equal_capacity(per,3,True),
            'photo_id_collisions':pc,'shared_observation_ids':oc,'metadata_only':True,'pixels_fetched':False,
            'split_created':False,'prior_exposure_certified_complete':False,'scientific_validation':False,
            'geographic_transfer_test':False}
def run(folder):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);rows=base+ac+quality.reconstructed(folder)
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior source resolution orders disagree')
    snap={};regions={}
    for cell in pair.CELLS[:2]:
        one=atl.scan(cell,100,'asc',places_map=PLACES);two=atl.scan(cell,50,'desc',places_map=PLACES)
        if one!=two:raise ValueError('Diodon metadata orders disagree')
        snap[cell[0]],regions[cell[0]]=one
    excluded=mixed.source_groups(rows,pids,known,snap)
    return summarize(snap,regions,excluded)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args().archives)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError,ImportError):
        print('Diodon cooccurrence preflight incomplete; no partial result.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
