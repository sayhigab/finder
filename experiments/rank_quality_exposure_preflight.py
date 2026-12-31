"""Conservatively add reconstructed Naso exposure and a larger-image gate.

The historical source selection was reconstructed, not restored from the
original exact manifest. Treat its 18 source leads as exclusions only.
No image downloads, score-driven selection, split assignment, or raw IDs.
"""
import argparse
from datetime import datetime,timezone
import json
import re
from pathlib import Path
import sys
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint
from experiments import inat_rank_group_preflight as rank
from finder_audit import source_photo_provenance_leads as leads

RECON='Finder-Naso-stage2-exposure-reconstructed-20261231.zip'
RECON_SHA='0546305e141485c26149c4c8d66c364742863cb90fddb1765762f03fd21344f2'
MIN_MINOR=800


def reconstructed(folder):
    with mixed.pinned_zip(folder,RECON,RECON_SHA) as z:
        obj=prior.read_obj(z,'reconstructed.private.json');agg=prior.read_obj(z,'reconstruction-aggregate.private.json')
    if obj.get('reconstruction_not_exact_original') is not True or agg.get('exact_prior_manifest_pin_recovered') is not False:
        raise ValueError('Historical reconstruction purpose changed')
    rows=obj['rows']
    if (len(rows)!=18 or len({r['observation_id'] for r in rows})!=18 or len({r['photo_id'] for r in rows})!=18
        or len({r['observer_id'] for r in rows})!=18 or sum(r['head_bytes'] for r in rows)!=13365640
        or sum(r['license']=='cc-by' for r in rows)!=12 or sum(r['license']=='cc0' for r in rows)!=6
        or sum(r['agreements']==1 for r in rows)!=3 or any(type(r['head_bytes']) is not int or r['head_bytes']<=0 for r in rows)):
        raise ValueError('Historical reconstruction aggregate changed')
    result=[]
    for r in rows:
        obs,photo,observer=r['observation_id'],r['photo_id'],r['observer_id']
        url=r.get('original_url') or ''; matched=re.fullmatch(r'https://inaturalist-open-data\.s3\.amazonaws\.com/photos/([1-9][0-9]*)/original\.[A-Za-z]+(?:\?[^#]*)?',url)
        if (not all(rank.positive(x) for x in (obs,photo,observer)) or matched is None or int(matched[1])!=photo
                or leads.photo_id(url) not in (None,photo)):
            raise ValueError('Invalid reconstructed identity')
        result.append((obs,photo,observer))
    return result


def larger_photos(observation,projected):
    accepted=set(projected[6]);out=[]
    for photo in observation.get('photos',[]):
        if photo.get('id') not in accepted:continue
        d=photo.get('original_dimensions') or {};w=d.get('width');h=d.get('height')
        if rank.positive(w) and rank.positive(h) and min(w,h)>=MIN_MINOR and not photo.get('moderator_actions'):
            out.append(photo['id'])
    return tuple(sorted(out))


def scan(cell,get,page_size,order):
    expected=None;out={};previous=None
    for page in range(1,rank.MAX_ROWS//page_size+2):
        obj=get(cell,page,page_size,order);total,records=obj.get('total_results'),obj.get('results')
        if (type(total) is not int or not 0<=total<=rank.MAX_ROWS or not isinstance(records,list)
                or len(records)>page_size or (expected is not None and total!=expected)):
            raise ValueError('Unstable source population')
        expected=total
        for obs in records:
            r=rank.project(cell,obs);oid=r[0]
            if oid in out or (previous is not None and ((order=='asc' and oid<=previous) or (order=='desc' and oid>=previous))):
                raise ValueError('Repeated/unordered source identity')
            out[oid]=(r,larger_photos(obs,r));previous=oid
        if len(out)==expected:return out
        if len(records)!=page_size or len(out)>expected:raise ValueError('Incomplete public metadata pages')
    raise ValueError('Metadata page budget exceeded')


def quality_snapshots(snapshot):
    standard={k:{o:(*r[:4],r[4] and r[7]>=1,*r[5:]) for o,(r,p) in rec.items()} for k,rec in snapshot.items()}
    # Keep all IDs for exact collision screening even if the high-res photo
    # subset is empty. Only replace the allowed-photo tuple, not observations.
    larger={k:{o:(*r[:4],r[4] and r[7]>=1,r[5],p,r[7]) for o,(r,p) in rec.items()} for k,rec in snapshot.items()}
    return standard,larger


def summarize(snapshot,base_rows,recon_rows,photoids,known_base,known_all):
    standard,larger=quality_snapshots(snapshot)
    g=joint.groups(standard)[0];h=joint.groups(larger)[0]
    prev=mixed.source_groups(base_rows,photoids,known_base,standard)
    all_ex=mixed.source_groups(base_rows+recon_rows,photoids,known_all,standard)
    base={k:v-prev for k,v in g.items()};extra={k:v-all_ex for k,v in g.items()};hi={k:v-all_ex for k,v in h.items()}
    before=set.union(*base.values());after=set.union(*extra.values())
    return {'schema':'finder-rank-quality-exposure-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
        'reconstructed_lead_rows':len(recon_rows),'reconstructed_exact_original_certified':False,'known_base_observers':len(known_base),
        'known_observers_with_reconstructed_leads':len(known_all),'additional_current_groups_excluded':len(before-after),
        'observer_proxies_before_reconstructed_exclusion':len(before),'observer_proxies_after_reconstructed_exclusion':len(after),
        'observer_proxies_after_800px_gate':len(set.union(*hi.values())),'minimum_original_minor_dimension':MIN_MINOR,
        'remaining_by_cell':{k:{'after_reconstructed_exclusion':len(extra[k]),'after_800px_gate':len(hi[k])} for k in extra},
        'designs':{f'mixed_min_{n}_per_region_per_role':{'prior_known_exclusion':mixed.compare(base,n),
            'after_reconstructed_exposure_exclusion':mixed.compare(extra,n),'after_800px_gate':mixed.compare(hi,n)} for n in (0,1,2)},
        'metadata_only':True,'split_created':False,'image_pixels_fetched':False,'independence_certified':False,
        'prior_exposure_exclusions_complete':False,'geographic_transfer_test':False}


def run(folder):
    naso=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder);ac,photoids,_=mixed.bank_exposure(bank,mirrors);base=naso+ac;recon=reconstructed(folder)
    # Resolve both reconstructed and base queries twice. If a reconstructed
    # identity has changed since the saved lead, fail closed before selection.
    a,known,m=prior.resolve(base+recon,prior.fetch,'asc',20);b,k2,m2=prior.resolve(base+recon,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Exposure lookup orders disagree')
    known_base={a[o][0] for o,_,_ in base}|{old for _,_,old in base if old is not None}
    snapshots={}
    for cell in prior.REGIONS:
        a1=scan(cell,rank.fetch,100,'asc');b1=scan(cell,rank.fetch,50,'desc')
        if a1!=b1:raise ValueError('Quality source metadata orders disagree')
        snapshots['/'.join(cell[:2])]=a1
    return summarize(snapshots,base,recon,photoids,known_base,known)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:out=run(p.parse_args(argv).archives)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Quality/exposure preflight incomplete; no partial results.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
