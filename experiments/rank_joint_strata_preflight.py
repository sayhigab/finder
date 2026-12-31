"""Conditional group capacity for separate external genus calibration/test.

Only source metadata is inspected. One observer can fill at most one slot
across all strata; observer identities and assignments are never emitted.
Hall slack is structural, not biological independence or qualified samples.
"""
from collections import defaultdict
from datetime import datetime,timezone
from itertools import combinations
import json
import sys
from experiments import inat_rank_group_preflight as rank

HI=tuple(c for c in rank.CELLS if c[0]=='HI')
GBR=rank.GBR_CELLS
FP=tuple(('FP',g,tid,6748) for _,g,tid,_ in GBR)
CELLS=HI+GBR+FP
# All protocols fixed before any pixel or model score. The FP options are
# structural alternatives after the prior nominal/strict metadata preflights.
DESIGNS={'HI20_GBR10':{'HI':20,'GBR':10},
         'HI15_FP5_GBR10':{'HI':15,'FP':5,'GBR':10},
         'HI18_FP2_GBR10':{'HI':18,'FP':2,'GBR':10}}


def groups(snapshots):
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for label,rows in snapshots.items():
        for row in rows.values():
            obs_cells[row[0]].add(label)
            for pid in row[5]:owners[pid].add(row[0])
    repeated={pid for pid,os in owners.items() if len(os)>1}
    duplicate_obs={oid for oid,labels in obs_cells.items() if len(labels)>1}
    g={};stats={}
    for label,rows in snapshots.items():
        eligible=[row for row in rows.values() if row[4] and row[6] and row[0] not in duplicate_obs and not set(row[5])&repeated]
        g[label]={row[2] for row in eligible}
        stats[label]={'nominal_observations':len(rows),'strict_metadata_observations':len(eligible),
                      'strict_photos':sum(len(row[6]) for row in eligible),'observer_proxies':len(g[label]),
                      'observer_day_proxies':len({(row[2],row[3]) for row in eligible})}
    return g,stats,len(repeated),len(duplicate_obs)


def capacity(groups,quota):
    keys=sorted(quota)
    if not keys or len(keys)>12 or set(keys)-set(groups) or any(type(q) is not int or q<1 for q in quota.values()):
        raise ValueError('Invalid bounded structural quota')
    roster={}
    def augment(slot,seen):
        for observer in sorted(groups[slot[0]]):
            if observer in seen:continue
            seen.add(observer);prior=roster.get(observer)
            if prior is None or augment(prior,seen):
                roster[observer]=slot;return True
        return False
    for key in keys:
        for i in range(quota[key]):augment((key,i),set())
    # Replicate a cell's observer neighborhood quota times: Hall condition
    # over subsets of complete neighborhoods covers all partial slot subsets.
    slack=None
    for size in range(1,len(keys)+1):
        for subset in combinations(keys,size):
            margin=len(set.union(*(groups[k] for k in subset)))-sum(quota[k] for k in subset)
            if slack is None or margin<slack:slack=margin
    goals=sum(quota.values())
    if (len(roster)==goals)!=(slack>=0):
        raise ValueError('Matching and Hall bound disagree')
    return {'slots':goals,'maximum_matched':len(roster),'minimum_hall_slack':slack,
            'structurally_feasible':len(roster)==goals,
            'arbitrary_observer_removals_guaranteed_by_bound':max(0,slack) if slack>=0 else None}


def summarize(snapshots):
    g,stats,photo_collisions,obs_collisions=groups(snapshots)
    regions={r:set.union(*(v for k,v in g.items() if k.startswith(r+'/'))) for r in ('HI','GBR','FP')}
    result={'schema':'finder-rank-joint-strata-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'cells':stats,'regional_distinct_observer_proxies':{k:len(v) for k,v in regions.items()},
            'pairwise_regional_observer_overlap':{a+'/'+b:len(regions[a]&regions[b]) for a,b in combinations(regions,2)},
            'all_distinct_observers':len(set.union(*regions.values())),
            'cross_observation_photo_id_collisions':photo_collisions,'shared_observation_ids':obs_collisions,
            'designs':{},'metadata_only':True,'image_pixels_fetched':False,'split_created':False,
            'independence_certified':False,'prior_exposure_exclusions_complete':False}
    for name,plan in DESIGNS.items():
        quota={k:plan[k.split('/')[0]] for k in g if k.split('/')[0] in plan}
        result['designs'][name]={'quota_per_genus_by_region':plan,**capacity(g,quota)}
    return result


def run():
    snapshots={}
    for cell in CELLS:
        a=rank.scan(cell,rank.fetch,100,'asc');b=rank.scan(cell,rank.fetch,50,'desc')
        if a!=b:
            raise ValueError('Independent metadata order disagrees')
        snapshots['/'.join(cell[:2])]=a
    return summarize(snapshots)


def main():
    try:out=run()
    except (ValueError,KeyError,TypeError,OSError,AttributeError):
        print('Joint strata preflight incomplete; no partial aggregate published.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=='__main__':
    raise SystemExit(main())
