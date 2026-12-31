"""Exclude observer proxies of already viewed Naso development sources.

Read only pinned private archive metadata, not photographs. Resolve exact
public observation IDs to current observer proxies, then exclude those
observers globally from a prospective rank-capacity screen. This is a known
exposure lower bound, not an inventory of all historical exposures or an
independent biological benchmark. No identifiers or split assignments emitted.
"""
import argparse
from collections import defaultdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from zipfile import ZipFile
from experiments import inat_rank_group_preflight as rank
from experiments import rank_joint_strata_preflight as joint
from finder_audit import source_photo_provenance_leads as leads

ARCHIVES={
 'Finder_Naso_quality_technical_dev.zip':('3c719d1a445e3194fe9c9d1dd56de5af6f4ff91ea17cda4f2ac22e0584ce7415',('wave1/acquired.json','wave2/preview-acquired.json'),35),
 'Finder-Naso-unseen-congener-dev-20261231.zip':('f5e1566502f98969184435a205af0ec9520e37ef2c141d8912e64ccd5bc72e13',('private-evidence/plan-private.json',),12),
 'Finder-Naso-outgroup-size-first-dev-20261231.zip':('6cc383c404e883d345dd275b04ffefb733116d05636e5028b9c0b1c5828caea3',('private-evidence/plan-private.json',),6),
}
ID=tuple(('ID',g,tid,6966) for _,g,tid,_ in joint.GBR)
REGIONS=joint.CELLS+ID
# Larger alternative chosen by nominal support among JP/PH/ID, before pixel
# access. The protocols below are structural alternatives, not fitted scores.
DESIGNS={**joint.DESIGNS,'ID20_GBR10':{'ID':20,'GBR':10},
         'HI10_ID10_GBR10':{'HI':10,'ID':10,'GBR':10},
         'HI8_ID10_FP2_GBR10':{'HI':8,'ID':10,'FP':2,'GBR':10},
         'ID20_GBR8_FP2':{'ID':20,'GBR':8,'FP':2}}
API='https://api.inaturalist.org/v1/observations'


def read_obj(z,name):
    if z.getinfo(name).file_size>512*1024:raise ValueError('Archive metadata exceeds limit')
    return json.loads(z.read(name))


def exposed_rows(folder):
    result=[]
    for name,(pin,members,expected) in ARCHIVES.items():
        p=folder/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=pin:
            raise ValueError('Frozen archive mismatch')
        rows=[]
        with ZipFile(p) as z:
            for member in members:
                obj=read_obj(z,member);rows.extend(obj.get('rows',obj.get('candidates')))
            if members==('private-evidence/plan-private.json',):
                # Every planned source actually had a downloaded preview. Do
                # not exclude a never-seen prospective candidate as exposure.
                acquired=read_obj(z,'private-evidence/preview-acquired.json')
                mapname='private-evidence/blind-preview-map.json' if 'unseen' in name else 'private-evidence/blind-map.json'
                blind=read_obj(z,mapname)
                if ({x['blind'] for x in acquired}!={x['blind'] for x in blind}
                    or {x['id'] for x in blind}!={x['id'] for x in rows}
                    or len(acquired)!=expected or len(blind)!=expected):
                    raise ValueError('Preview acquisition/selection mismatch')
        if len(rows)!=expected:
            raise ValueError('Frozen acquired source count changed')
        for r in rows:
            obs=r['observation_id'];photo=r['photo_id'];observer=r.get('observer_id')
            if (not rank.positive(obs) or not rank.positive(photo) or
                (observer is not None and not rank.positive(observer)) or
                leads.photo_id(r.get('original_url')) not in (None,photo)):
                raise ValueError('Invalid prior source identity')
            # Legacy CDN formats can be unrecognized; exact photo membership
            # in the public source observation is independently required in resolve.
            result.append((obs,photo,observer))
    if len(result)!=53 or len({x[0] for x in result})!=53 or len({x[1] for x in result})!=53:
        raise ValueError('Frozen prior exposure population changed')
    return result


def fetch(ids,order):
    q={'id':','.join(map(str,ids)),'per_page':100,'order_by':'id','order':order}
    req=Request(API+'?'+urlencode(q),headers={'User-Agent':'Finder bounded metadata exposure audit','Accept':'application/json'})
    with urlopen(req,timeout=35) as response:raw=response.read(16*1024*1024+1)
    if len(raw)>16*1024*1024:raise ValueError('Source metadata too large')
    return json.loads(raw)


def resolve(rows,get,order,chunk):
    ids=sorted({x[0] for x in rows},reverse=order=='desc');out={}
    for start in range(0,len(ids),chunk):
        batch=ids[start:start+chunk];x=get(batch,order)
        if x.get('total_results')!=len(batch) or len(x.get('results',[]))!=len(batch):
            raise ValueError('Incomplete prior source lookup')
        for obs in x['results']:
            oid=obs.get('id');observer=(obs.get('user') or {}).get('id')
            photos={p.get('id') for p in obs.get('photos',[]) if rank.positive(p.get('id'))}
            if oid not in batch or oid in out or not rank.positive(observer):
                raise ValueError('Invalid or repeated observation source')
            out[oid]=(observer,photos)
    if len(out)!=len(ids):raise ValueError('Missing prior source')
    if any(photo not in out[obs][1] for obs,photo,_ in rows):
        raise ValueError('Historical photo/observation source changed')
    # If a prior declared user and current source conflict, quarantine both.
    observers={o for o,_ in out.values()}|{o for _,_,o in rows if o is not None}
    mismatches=sum(old is not None and out[obs][0]!=old for obs,_,old in rows)
    return out,observers,mismatches


def excluded_observers(rows,known,snapshots):
    obs={x[0] for x in rows};photos={x[1] for x in rows};affected=set(known)
    for records in snapshots.values():
        for r in records.values():
            if r[0] in obs or set(r[5])&photos:
                if rank.positive(r[2]):affected.add(r[2])
    return affected


def summarize(rows,known,mismatches,snapshots):
    g,stats,photo_collision,obs_collision=joint.groups(snapshots)
    affected=excluded_observers(rows,known,snapshots)
    remaining={k:v-affected for k,v in g.items()}
    regions={r:set.union(*(v for k,v in g.items() if k.startswith(r+'/'))) for r in ('HI','GBR','FP','ID')}
    left={r:set.union(*(v for k,v in remaining.items() if k.startswith(r+'/'))) for r in regions}
    outputs={}
    for name,plan in DESIGNS.items():
        quota={k:plan[k.split('/')[0]] for k in g if k.split('/')[0] in plan}
        outputs[name]={'quota_per_genus_by_region':plan,'before_known_exclusion':joint.capacity(g,quota),
                      'after_known_exclusion':joint.capacity(remaining,quota)}
    return {'schema':'finder-rank-known-exposure-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
            'prior_acquired_metadata_records':len(rows),'prior_resolved_observations':len({x[0] for x in rows}),
            'prior_observer_proxies':len(known),'prior_observer_metadata_mismatches':mismatches,
            'current_observer_groups_removed':len(set.union(*g.values())&affected),
            'before_regional_observer_proxies':{k:len(v) for k,v in regions.items()},
            'after_regional_observer_proxies':{k:len(v) for k,v in left.items()},
            'by_cell':{k:{**stats[k],'known_observer_groups_removed':len(g[k]&affected),
                          'remaining_observer_proxies':len(remaining[k])} for k in g},
            'current_cross_observation_photo_id_collisions':photo_collision,'current_shared_observation_ids':obs_collision,
            'designs':outputs,'metadata_only':True,'image_pixels_fetched':False,'split_created':False,
            'prior_exposure_exclusions_complete':False,'independence_certified':False}


def run(folder):
    rows=exposed_rows(folder)
    a,known,mismatch=resolve(rows,fetch,'asc',20);b,known2,mismatch2=resolve(rows,fetch,'desc',13)
    if a!=b or known!=known2 or mismatch!=mismatch2:raise ValueError('Prior source lookups disagree')
    snapshots={}
    for cell in REGIONS:
        asc=rank.scan(cell,rank.fetch,100,'asc');desc=rank.scan(cell,rank.fetch,50,'desc')
        if asc!=desc:raise ValueError('Prospective source metadata orders disagree')
        snapshots['/'.join(cell[:2])]=asc
    return summarize(rows,known,mismatch,snapshots)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args(argv).archives)
    except (KeyError,AttributeError,ValueError,TypeError,OSError,RuntimeError):
        print('Known exposure preflight incomplete; no partial result published.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=='__main__':
    raise SystemExit(main())
