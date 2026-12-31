"""Compare three fixed pairs of Brazilian coastal species using global metadata.

A pair is not the entire genus. Mixed global data are not a test in Brazil.
No records are selected, no pixels fetched, no model scores consulted.
"""
import json
import sys
from collections import defaultdict
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from experiments import inat_rank_group_preflight as rank
from experiments import rank_joint_strata_preflight as joint
from experiments import rank_quality_exposure_preflight as quality
from finder_audit import api_photo_intake as intake

# Fixed prior to inspecting imagery. Species confirmed in Brazilian coastal
# checklist sources; this contrast does not claim genus-complete coverage.
CELLS=(
    ('Diodon holocanthus',49269,49271,127402),
    ('Diodon hystrix',52313,49271,127403),
    ('Gymnothorax funebris',120125,47315,158583),
    ('Gymnothorax moringa',128105,47315,158584),
    ('Sphoeroides greeleyi',57377,49267,275276),
    ('Sphoeroides testudineus',317382,49267,158936),
)
MAX_ROWS=1200
BR=6878

def fetch(cell,page,size,order):
    q={'taxon_id':cell[1],'quality_grade':'research','captive':'false',
       'photo_license':'cc-by,cc0','d1':rank.START,'d2':rank.AS_OF,
       'order_by':'id','order':order,'page':page,'per_page':size}
    req=Request(rank.API+'?'+urlencode(q),headers={'User-Agent':'Finder coastal paired species metadata preflight'})
    with urlopen(req,timeout=35) as r:raw=r.read(rank.MAX_PAGE_BYTES+1)
    if len(raw)>rank.MAX_PAGE_BYTES:raise ValueError('Page exceeds bound')
    return json.loads(raw)

def project(cell,row):
    name,tid,genus,_=cell
    oid=row.get('id');tax=row.get('taxon') or {};uid=(row.get('user') or {}).get('id')
    if not rank.positive(oid):raise ValueError('Invalid observation ID')
    photos=row.get('photos') or []
    if not isinstance(photos,list) or not all(isinstance(p,dict) for p in photos):raise ValueError('Invalid photo metadata')
    pids=tuple(sorted(p['id'] for p in photos if rank.positive(p.get('id'))))
    if len(pids)!=len(set(pids)):raise ValueError('Duplicate within observation')
    day=row.get('observed_on')
    corroborators={i['user']['id'] for i in (row.get('identifications') or [])
                   if i.get('current') is True and rank.positive((i.get('user') or {}).get('id'))
                   and i['user']['id']!=uid and (i.get('taxon') or {}).get('id')==tid}
    ok=(tax.get('name')==name and tax.get('id')==tid and tax.get('rank')=='species'
       and tax.get('is_active') is True and genus in (tax.get('ancestor_ids') or [])
       and row.get('community_taxon_id')==tid and row.get('quality_grade')=='research'
       and row.get('captive') is False and (row.get('wild') is True or row.get('wild') is None)
       and type(row.get('num_identification_disagreements')) is int
       and row['num_identification_disagreements']==0 and rank.positive(uid)
       and isinstance(day,str) and intake.calendar_day(day)==day and rank.START<=day<=rank.AS_OF
       and bool(corroborators))
    ids=tuple(sorted(p['id'] for p in photos if rank.permitted(p)))
    base=(oid,name,uid if rank.positive(uid) else None,day,bool(ok),pids,ids,len(corroborators))
    hi=quality.larger_photos(row,base)
    return (*base[:6],hi,base[7]),BR in (row.get('place_ids') or [])

def scan(cell,get=fetch,size=100,order='asc'):
    out={};expected=None;last=None
    for page in range(1,MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):
            raise ValueError('Population too large or unstable')
        expected=n
        for raw in rs:
            row,br=project(cell,raw);oid=row[0]
            if oid in out or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):
                raise ValueError('Unordered or repeated source identity')
            out[oid]=(row,br);last=oid
        if len(out)==n:return out
        if len(out)>n or len(rs)!=size:raise ValueError('Incomplete source metadata')
    raise ValueError('Page limit exceeded')

def summarize(snapshot):
    all_rows={name:{oid:row for oid,(row,br) in records.items()} for name,records in snapshot.items()}
    g,stats,pc,oc=joint.groups(all_rows)
    # Determine BR subset without re-running collision screening. Global photo
    # ID collisions may disqualify a superficially distinct BR observation.
    owners=defaultdict(set);cells=defaultdict(set)
    for name,records in all_rows.items():
        for oid,row in records.items():
            cells[oid].add(name)
            for p in row[5]:owners[p].add(oid)
    collisions={p for p,ids in owners.items() if len(ids)>1}
    duplicate_obs={oid for oid,names in cells.items() if len(names)>1}
    brgroups={}
    for name,records in snapshot.items():
        rows=[row for oid,(row,br) in records.items() if br and row[4] and row[6]
              and oid not in duplicate_obs and not set(row[5])&collisions]
        brgroups[name]={row[2] for row in rows}
        stats[name]['BR_nominal_in_global_records']=sum(br for row,br in records.values())
        stats[name]['BR_strict_metadata_observations']=len(rows)
        stats[name]['BR_observer_proxies']=len(brgroups[name])
    results={}
    for genus in sorted({n.split()[0] for n in snapshot}):
        ns=[n for n in snapshot if n.split()[0]==genus]
        if len(ns)!=2:raise ValueError('Expected exactly two species per candidate pair')
        results[genus]={'global':joint.capacity(g,{n:30 for n in ns}),
                        'BR_only':joint.capacity(brgroups,{n:30 for n in ns})}
    return {'schema':'finder-coastal-species-pair-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'start':rank.START,'end':rank.AS_OF,'minimum_original_minor_px':quality.MIN_MINOR,
            'species':stats,'pair_designs':results,'cross_observation_photo_collisions':pc,'shared_observation_ids':oc,
            'split_created':False,'pixels_fetched':False,'metadata_only':True,'prior_exposure_exclusion_completed':False,
            'identity_rights_event_modality_verified':False,'geographic_transfer_test':False,
            'genus_complete':False,'scientific_validation':False}

def run():
    snapshots={}
    for cell in CELLS:
        a=scan(cell,size=100,order='asc');b=scan(cell,size=50,order='desc')
        if a!=b:raise ValueError('Independent metadata query disagreement')
        snapshots[cell[0]]=a
    return summarize(snapshots)

def main():
    try:out=run()
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Paired species preflight incomplete; no partial aggregate.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0

if __name__=='__main__':raise SystemExit(main())
