"""Prospective mixed-region genus designs with known prior source exclusions.

Only metadata from pinned private registries and public source APIs is read.
No image is opened, no observer/observation is emitted or assigned to a split.
A precise max-flow / forced-min-cut bound is structural, not scientific proof.
"""
import argparse
from collections import defaultdict,deque
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.request import Request,urlopen
from zipfile import ZipFile
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint
from experiments import inat_rank_group_preflight as rank
from experiments.acanthurus_historical_satellite_compare import manifest_rows,REG,SAT_PINS
from finder_audit import source_photo_provenance_leads as leads

BANKS={
 'Finder-Acanthurus-bank16-snapshot-metadata.zip':('258bb999a022bb0860f68565fadf6d66f504e452852476c652df9e65d36c5c60','registry16.json',REG,85),
 'Finder-Acanthurus-bahianus-pre2024-development.zip':('da23a159127cb463caa996451cd8f8b31cc72636457a2672c301084c768c7e52','registry1.json',SAT_PINS[0],5),
 'Finder-Acanthurus-chirurgus-coeruleus-pre2024-development.zip':('f12b6d39477e6ca12f7d278e46558148bcd84c00aac8d6908a7b9b28e69681f2','registry1.json',SAT_PINS[1],7),
}
ALIAS='Finder-preflight-source-aliases-20261231.zip'
ALIAS_SHA='e434e7eb1fd8a41a1676c9d367fa6f7345ebd5da9831e9fc1e79bdf186598dce'
OBS=re.compile(r'https://(?:www\.)?inaturalist\.org/observations/([1-9][0-9]*)/?')
GBIF=re.compile(r'https://www\.gbif\.org/occurrence/([1-9][0-9]*)/?')
INAT_GBIF='50c9509d-22c7-4a22-a47d-8c48425ef4a7'
REGIONS=('HI','GBR','FP','ID')
GENERA=('Acanthurus','Naso','Zebrasoma')


def bounded_json(url):
    req=Request(url,headers={'User-Agent':'Finder public metadata provenance audit','Accept':'application/json'})
    with urlopen(req,timeout=35) as r:raw=r.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError('Source metadata exceeds limit')
    return json.loads(raw)


def pinned_zip(folder,name,sha):
    p=folder/name
    if hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise ValueError('Private archive pin mismatch')
    return ZipFile(p)


def bank_rows(folder):
    rows=[]
    for name,(sha,entry,regsha,n) in BANKS.items():
        with pinned_zip(folder,name,sha) as z:r=manifest_rows(z,entry,regsha)['rows']
        if len(r)!=n:raise ValueError('Frozen registry count changed')
        rows+=r
    if len(rows)!=97:raise ValueError('Expected 97 prior origins')
    with pinned_zip(folder,ALIAS,ALIAS_SHA) as z:
        snapshot=json.loads(z.read('commons-slim.json'))
    mirrors=leads.commons_mirrors(rows,snapshot)
    return rows,mirrors


def gbif_source(record,key,photo):
    if record.get('key')!=key or record.get('datasetKey')!=INAT_GBIF:
        raise ValueError('GBIF source identity mismatch')
    ids={int(m[1]) for k in ('occurrenceID','references','catalogNumber') if isinstance(record.get(k),str) and (m:=OBS.fullmatch(record[k]))}
    media={leads.photo_id(x.get('identifier')) for x in record.get('media',[]) if isinstance(x,dict)}
    if len(ids)!=1 or photo not in media:raise ValueError('Missing exact iNat observation/media link')
    return next(iter(ids))


def bank_exposure(rows,mirrors,get=bounded_json):
    direct=[];mirrorids=set();photoids=set();counts=defaultdict(int)
    for row in rows:
        source=row['source_page'];asset=row['asset_url'];pid=leads.photo_id(asset) or leads.photo_id(source)
        if pid is not None:photoids.add(pid)
        if (m:=OBS.fullmatch(source)) is not None:
            if not rank.positive(pid):raise ValueError('Missing iNat photo identity')
            direct.append((int(m[1]),pid,None));counts['inat_direct_rows']+=1
        elif (m:=GBIF.fullmatch(source)) is not None and pid is not None:
            key=int(m[1]);obs=gbif_source(get('https://api.gbif.org/v1/occurrence/'+str(key)),key,pid)
            direct.append((obs,pid,None));counts['gbif_exact_inat_rows']+=1
        elif (p:=mirrors.get(leads.commons_title(source))) is not None:
            mirrorids.add(p);counts['commons_linked_rows']+=1
        else:counts['other_unresolved_source_rows']+=1
    if sum(counts.values())!=len(rows):raise ValueError('Source row count mismatch')
    return sorted(set(direct)),photoids|mirrorids,dict(counts)


def group_union(groups,keys):
    return set().union(*(groups[k] for k in keys))


def expand_design(g,minimum):
    if minimum not in (0,1,2):raise ValueError('Unknown mixed quota')
    expanded={};quotas={}
    for genus in GENERA:
        keys=[r+'/'+genus for r in REGIONS];pool=group_union(g,keys)
        for role,total in (('calibration',10),('test',20)):
            if minimum:
                for key in keys:
                    label=role+'/'+key;expanded[label]=g[key];quotas[label]=minimum
            rest=total-len(keys)*minimum
            if rest<0:raise ValueError('Invalid mixed quota')
            if rest:
                label=role+'/mixed/'+genus;expanded[label]=pool;quotas[label]=rest
    return expanded,quotas


def flow_value(groups,quota,force=None):
    """Maximum flow; forcing one neighborhood onto source side computes Hall margin."""
    labels=sorted(quota);people=sorted(set().union(*(groups[k] for k in labels)))
    idx={p:i+1+len(labels) for i,p in enumerate(people)};n=2+len(labels)+len(people);sink=n-1
    graph=[[] for _ in range(n)]
    def edge(a,b,cap):
        graph[a].append([b,cap,len(graph[b])]);graph[b].append([a,0,len(graph[a])-1])
    inf=sum(quota.values())+len(people)+1
    for i,k in enumerate(labels,1):
        edge(0,i,inf if k==force else quota[k])
        for person in groups[k]:edge(i,idx[person],inf)
    for person in people:edge(idx[person],sink,1)
    total=0
    while True:
        level=[-1]*n;level[0]=0;q=deque([0])
        while q:
            v=q.popleft()
            for w,c,_ in graph[v]:
                if c and level[w]<0:level[w]=level[v]+1;q.append(w)
        if level[sink]<0:return total
        it=[0]*n
        def send(v,f):
            if v==sink:return f
            while it[v]<len(graph[v]):
                e=graph[v][it[v]];w,c,rev=e
                if c and level[w]==level[v]+1:
                    p=send(w,min(f,c))
                    if p:e[1]-=p;graph[w][rev][1]+=p;return p
                it[v]+=1
            return 0
        while (p:=send(0,inf)):total+=p


def capacity(groups,quota):
    if (not quota or len(quota)>40 or set(quota)!=set(groups) or any(type(v) is not int or v<1 for v in quota.values())):
        raise ValueError('Invalid mixed quotas')
    total=sum(quota.values());maximum=flow_value(groups,quota)
    slack=min(flow_value(groups,quota,k)-total for k in quota)
    if (maximum==total)!=(slack>=0):raise ValueError('Matching/Hall disagreement')
    return {'slots':total,'maximum_matched':maximum,'minimum_hall_slack':slack,
            'structurally_feasible':maximum==total,
            'arbitrary_observer_removals_guaranteed_by_bound':slack if slack>=0 else None}


def compare(g,minimum):
    a,b=expand_design(g,minimum);return capacity(a,b)


def source_groups(rows,photoids,known,snapshots):
    affected=set(known);obs={r[0] for r in rows};pids=photoids|{r[1] for r in rows}
    for s in snapshots.values():
        for row in s.values():
            if (row[0] in obs or set(row[5])&pids) and rank.positive(row[2]):affected.add(row[2])
    return affected


def summarize(snapshots,rows,photoids,known,counts):
    g,stats,photo_collisions,obs_collisions=joint.groups(snapshots)
    affected=source_groups(rows,photoids,known,snapshots);remaining={k:v-affected for k,v in g.items()}
    # At least one current corroborating identifier other than observer is
    # a stricter *community* signal, not taxonomic expertise.
    # Preserve all original cross-observation photo collision exclusions by
    # using the original row population, only flipping the eligibility bit.
    strict={k:{oid:(*r[:4],r[4] and r[7]>=1,*r[5:]) for oid,r in s.items()} for k,s in snapshots.items()}
    corroborated=joint.groups(strict)[0];corroborated={k:v-affected for k,v in corroborated.items()}
    return {'schema':'finder-rank-mixed-capacity-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
        'source_exposure_counts':counts,'known_observer_proxies':len(known),'known_source_photo_ids':len(photoids|{r[1] for r in rows}),
        'current_observer_groups_removed':len(set.union(*g.values())&affected),
        'current_photo_id_collisions':photo_collisions,'current_shared_observation_ids':obs_collisions,
        'remaining_distinct_observer_proxies':len(set.union(*remaining.values())),
        'remaining_distinct_corroborated_observer_proxies':len(set.union(*corroborated.values())),
        'cell_remaining':{k:{'metadata_observer_proxies':len(remaining[k]),'corroborated_observer_proxies':len(corroborated[k])} for k in g},
        'designs':{f'mixed_min_{m}_per_region_per_role':{'before_known_exclusion':compare(g,m),'after_known_exclusion':compare(remaining,m),'after_known_exclusion_and_corroboration':compare(corroborated,m)} for m in (0,1,2)},
        'metadata_only':True,'split_created':False,'image_pixels_fetched':False,'independence_certified':False,'prior_exposure_exclusions_complete':False,'geographic_transfer_test':False}


def run(folder):
    naso=prior.exposed_rows(folder);bank,mirrors=bank_rows(folder)
    ac,photoids,counts=bank_exposure(bank,mirrors)
    rows=naso+ac
    a,known,mismatch=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or mismatch!=m2:raise ValueError('Prior source lookup orders disagree')
    counts.update({'naso_acquired_rows':len(naso),'acanthurus_registry_rows':len(bank),'acanthurus_resolved_photo_observation_pairs':len(ac),'all_resolved_observations':len(a),'prior_observer_metadata_mismatches':mismatch})
    s={}
    for cell in prior.REGIONS:
        a1=rank.scan(cell,rank.fetch,100,'asc');b1=rank.scan(cell,rank.fetch,50,'desc')
        if a1!=b1:raise ValueError('Metadata orders disagree')
        s['/'.join(cell[:2])]=a1
    return summarize(s,rows,photoids,known,counts)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args(argv).archives)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Mixed rank capacity preflight incomplete; no partial results.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
