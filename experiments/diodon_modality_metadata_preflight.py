"""Compare pre-pixel modality proxies after the failed size-first wave.

An Alive annotation does not establish underwater modality; text signals
do not establish condition or taxonomic identity. Exact source and photo
metadata are still needed. No notes, tags, identifiers or coordinates saved.
"""
import argparse
from collections import defaultdict
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sys
import unicodedata
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_coarse_grid_preflight as grid
from experiments import diodon_cooccurrence_preflight as co
from experiments import diodon_development_intake_acquire as acquire
from experiments import rank_mixed_capacity_preflight as mixed
from experiments import rank_quality_exposure_preflight as quality
from experiments import rank_known_exposure_preflight as prior
from experiments import rank_joint_strata_preflight as joint
POS=re.compile(r'\b(?:underwater|under water|scuba|snorkel\w*|free[ -]?div\w*|diving|dive|buce\w*|mergulh\w*|subaquat\w*|submarin\w*|plonge\w*|unterwasser|tauchen|sous[ -]marine?)\b|潜水|水中',re.I)
NEG=re.compile(r'\b(?:dead|carcass\w*|washed ashore|washed up|beached|stranded|dried|skeleton|remains|on the beach|on the sand|in hand|held in|caught on|cadaver\w*|mort[oa]s?|muert[oa]s?|carcac[ae]s?|encalhad[oa]s?|desecad[oa]s?|en la playa|na praia|en la arena|na areia)\b',re.I)
MODES=('all_after_exposure','alive_only','text_positive_only','alive_or_text_positive','alive_and_text_positive','not_explicitly_dead')

def signals(raw):
    anns={a.get('controlled_value_id') for a in raw.get('annotations') or []
          if isinstance(a,dict) and a.get('controlled_attribute_id')==17}
    values=[raw.get('description') or '']+list(raw.get('tags') or [])
    if not all(isinstance(v,str) for v in values):raise ValueError('Invalid bounded description/tag metadata')
    if sum(map(len,values))>100_000:raise ValueError('Text beyond bounded processing budget')
    text=' '.join(values)
    text=''.join(c for c in unicodedata.normalize('NFKD',text) if not unicodedata.combining(c)).casefold()
    return (18 in anns and not bool({19,20}&anns),19 in anns or 20 in anns,bool(POS.search(text)),bool(NEG.search(text)))

def accepted(sig,mode):
    alive,dead,pos,neg=sig
    if mode=='all_after_exposure':return True
    if dead or neg:return False
    if mode=='not_explicitly_dead':return True
    return {'alive_only':alive,'text_positive_only':pos,'alive_or_text_positive':alive or pos,'alive_and_text_positive':alive and pos}[mode]

def scan(cell,size,order,get=pair.fetch):
    rows={};meta={};expected=None;last=None
    for page in range(1,pair.MAX_ROWS//size+2):
        obj=get(cell,page,size,order);n=obj.get('total_results');rs=obj.get('results')
        if type(n) is not int or not 0<=n<=pair.MAX_ROWS or not isinstance(rs,list) or len(rs)>size or (expected is not None and n!=expected):raise ValueError('unstable source')
        expected=n
        for raw in rs:
            row,_=pair.project(cell,raw);oid=row[0]
            if oid in rows or (last is not None and ((order=='asc' and oid<=last) or (order=='desc' and oid>=last))):raise ValueError('unordered source')
            rows[oid]=row;meta[oid]=(bool(set(raw.get('place_ids') or [])&grid.AU),grid.grid(raw,30,15),signals(raw));last=oid
        if len(rows)==n:return rows,meta
        if len(rows)>n or len(rs)!=size:raise ValueError('incomplete source')
    raise ValueError('page limit')

def summarize(snapshot,meta,excluded,wave):
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            obs_cells[oid].add(n)
            for pid in row[5]:owners[pid].add(oid)
    collision={p for p,o in owners.items() if len(o)>1};ambiguous={o for o,ns in obs_cells.items() if len(ns)>1}
    names=sorted(snapshot);hold=set()
    for n,recs in snapshot.items():
        for oid,row in recs.items():
            if row[4] and row[6] and oid not in ambiguous and not set(row[5])&collision and meta[n][oid][0]:hold.add(row[2])
    affected=excluded|hold
    wave_rows={}
    for r in wave:
        oid=r['observation'];name=r['name']
        row=snapshot.get(name,{}).get(oid)
        if row is None or row[2]!=r['observer'] or r['photo'] not in row[5]:raise ValueError('Prior exploratory exposure identity unresolved')
        wave_rows[oid]=meta[name][oid][2]
    results={}
    for mode in MODES:
        per={n:defaultdict(set) for n in names}
        for n,recs in snapshot.items():
            for oid,row in recs.items():
                au,c,sig=meta[n][oid]
                if au or c is None or not row[4] or not row[6] or row[2] in affected or oid in ambiguous or set(row[5])&collision or not accepted(sig,mode):continue
                per[n][str(c)].add(row[2])
        shared=set(per[names[0]])&set(per[names[1]])
        gs={n:{k:per[n][k] for k in sorted(shared)} for n in names}
        results[mode]={'shared_cells':len(shared),'observer_proxies_all_cells':{n:len(set().union(*per[n].values())) for n in names},
                       'observer_proxies_shared_cells':{n:len(set().union(*gs[n].values())) for n in names},
                       'max_matched_equal_global':co.equal_capacity(gs)['maximum_matched'] if shared else 0,
                       'wave1_nonunderwater_that_would_pass_proxy':sum(accepted(v,mode) for v in wave_rows.values())}
    return {'schema':'finder-diodon-modality-metadata-preflight-v1','checked_utc':datetime.now(timezone.utc).isoformat(),
        'wave1_actual_underwater_qualified':0,'wave1_total':len(wave),'modality_proxies':results,
        'new_pixels_fetched':False,'metadata_only':True,'scientific_validation':False,'split_created':False,
        'prior_exposure_complete':False}

def run(folder,wave_path,pin):
    base=prior.exposed_rows(folder);bank,mirrors=mixed.bank_rows(folder)
    ac,pids,_=mixed.bank_exposure(bank,mirrors);rows=base+ac+quality.reconstructed(folder)
    wave=acquire.read_plan(wave_path,pin)['rows'];rows+= [(r['observation'],r['photo'],r['observer']) for r in wave]
    a,known,m=prior.resolve(rows,prior.fetch,'asc',20);b,k2,m2=prior.resolve(rows,prior.fetch,'desc',13)
    if a!=b or known!=k2 or m!=m2:raise ValueError('Prior source orders disagree')
    snap={};meta={}
    for cell in pair.CELLS[:2]:
        one=scan(cell,100,'asc');two=scan(cell,50,'desc')
        if one!=two:raise ValueError('Source metadata orders disagree')
        snap[cell[0]],meta[cell[0]]=one
    return summarize(snap,meta,mixed.source_groups(rows,pids,known,snap),wave)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    p.add_argument('--wave-plan',type=Path,required=True);p.add_argument('--wave-plan-sha256',required=True);a=p.parse_args()
    try:out=run(a.archives,a.wave_plan,a.wave_plan_sha256)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError,ImportError):
        print('Modality metadata preflight incomplete; no partial results.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
