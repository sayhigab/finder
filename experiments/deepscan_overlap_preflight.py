"""Check an external fish compilation for source overlap without image access.

A shared declared iNaturalist photo/observation identity is an exposure lead,
not a verified identical image or proof that particular weights saw it.
No individual IDs, URLs, observers or locations are emitted.
"""
from collections import Counter,defaultdict
from datetime import datetime,timezone
import hashlib
import json
import sys
from urllib.request import Request,urlopen
from experiments import inat_rank_group_preflight as rank
from finder_audit import source_photo_provenance_leads as leads

URL='https://huggingface.co/datasets/fish-gang/deepscan-dataset/resolve/c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b/dataset.json'
SHA='3b24a96bc1d8c5a7894cff9ba4750a65f49ee296f3c42d8f09d047c1d5d522da'
BYTES=3639722
CELL=rank.CELLS[0]


def dataset(raw):
    if len(raw)!=BYTES or hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError('Pinned metadata changed')
    obj=json.loads(raw)
    if set(obj)!={'labels','negative_labels','data','negative_data'} or [len(obj[k]) for k in ('labels','negative_labels','data','negative_data')]!=[12,2,5594,2200]:
        raise ValueError('Pinned metadata schema changed')
    return obj


def project_external(obj):
    labels={x['species_taxon_id']:x['species_scientific_name'] for x in obj['labels']}
    if len(labels)!=len(obj['labels']):
        raise ValueError('Duplicate label identity')
    groups=defaultdict(list)
    def push(name,bucket,row):
        if not isinstance(name,str) or not name.strip():
            raise ValueError('Missing source taxon name')
        pid=row['photo_id'];oid=row['observation_id'];license=row['photo_license']
        if not rank.positive(pid) or not rank.positive(oid):
            raise ValueError('Invalid source identity')
        groups[(bucket,name)].append((pid,oid,license if license in ('cc0','cc-by') else 'other_or_missing',leads.photo_id(row.get('photo_url_original'))==pid))
    for row in obj['data']:
        push(labels[row['species_taxon_id']],'pinned',row)
    for row in obj['negative_data']:
        if row['source']=='inaturalist':
            push(row['meta'].get('taxon_scientific_name'),'unknown_fish',row['meta'])
    return groups


def aggregate(groups, snapshots):
    repeated=defaultdict(set)
    for oid,name,uid,day,ok,allphotos,photos,corrob in snapshots.values():
        for pid in allphotos:
            repeated[pid].add(oid)
    collisions={pid for pid,owners in repeated.items() if len(owners)>1}
    all_external_obs={oid for rows in groups.values() for _,oid,_,_ in rows}
    all_external_photos={pid for rows in groups.values() for pid,_,_,_ in rows}
    external_verified_photos={pid for rows in groups.values() for pid,_,_,verified in rows if verified}
    species={}
    for name in sorted(rank.BR_TARGET):
        eligible=[row for row in snapshots.values() if row[1]==name and row[4] and row[6] and not set(row[5])&collisions]
        obs={row[0] for row in eligible};photos={p for row in eligible for p in row[6]}
        affected=[row for row in eligible if row[0] in all_external_obs or set(row[5])&all_external_photos]
        unaffected=[row for row in eligible if row not in affected]
        species[name]={'strict_observations':len(obs),'strict_photos':len(photos),
            'strict_observers':len({row[2] for row in eligible}),
            'strict_observer_days':len({(row[2],row[3]) for row in eligible}),
            'external_source_observation_overlap':len(obs&all_external_obs),
            'external_declared_photo_overlap':len(photos&all_external_photos),
            'external_recognized_url_photo_overlap':len(photos&external_verified_photos),
            'observations_with_any_overlap':len(affected),
            'remaining_after_exact_source_observation_exclusion':len(unaffected),
            'remaining_observers_proxy':len({row[2] for row in unaffected}),
            'remaining_observer_days_proxy':len({(row[2],row[3]) for row in unaffected})}
    out=[]
    for (bucket,name),rows in sorted(groups.items()):
        if not name.startswith(('Acanthurus ','Naso ')):
            continue
        out.append({'bucket':bucket,'name':name,'records':len(rows),'unique_photos':len({x[0] for x in rows}),
            'unique_observations':len({x[1] for x in rows}),'declared_license':dict(Counter(x[2] for x in rows)),
            'recognized_url_photo_id_match':sum(x[3] for x in rows)})
    return {'schema':'finder-deepscan-overlap-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
        'external_metadata_revision':'c7c9d76259a9eabf17cdb8cbd6a993bb829bd07b','external_metadata_sha256':SHA,
        'external_target_and_congener_rows':out,'brazil_recent_species':species,'current_source_photo_ids_in_multiple_observations':len(collisions),
        'external_inat_records':sum(len(rows) for rows in groups.values()),
        'external_unique_inat_photos':len(all_external_photos),
        'external_unique_inat_observations':len(all_external_obs),
        'metadata_only':True,'image_pixels_fetched':False,'split_created':False,'independence_certified':False,'model_exposure_proven':False}


def run():
    with urlopen(Request(URL,headers={'User-Agent':'Finder scientific metadata audit','Accept':'application/json'}),timeout=35) as response:
        raw=response.read(BYTES+1)
    groups=project_external(dataset(raw))
    asc=rank.scan(CELL,rank.fetch,100,'asc');desc=rank.scan(CELL,rank.fetch,50,'desc')
    if asc!=desc:
        raise ValueError('Two source metadata query orders disagree')
    return aggregate(groups,asc)


def main():
    try:out=run()
    except (ValueError,KeyError,TypeError,OSError,AttributeError):
        print('External corpus overlap screen incomplete; no result published.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=='__main__':
    raise SystemExit(main())
