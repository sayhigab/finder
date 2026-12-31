"""Acquire only a pinned exploratory Diodon wave; no training/test role.

Every planned observer remains an exposure even if an original fails. All
individual provenance stays in the explicitly private directory. No scores,
metadata guesses, replacement candidates, or source pixels in Git.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request,urlopen
from PIL import Image
from experiments import coastal_species_pair_preflight as pair
from experiments import diodon_development_intake_plan as plan
from finder_audit import api_photo_intake as intake
from finder_audit import source_photo_registry as registry

MAX_BYTES=24*1024*1024
URL=re.compile(r'https://inaturalist-open-data\.s3\.amazonaws\.com/photos/([1-9][0-9]*)/original\.(jpg|jpeg)')

def read_plan(path,pin):
    if (path.is_symlink() or path.parent.is_symlink() or path.parent.stat().st_uid!=os.getuid()
        or path.stat().st_uid!=os.getuid() or path.parent.stat().st_mode&0o077 or path.stat().st_mode&0o077):
        raise ValueError('Unprotected source plan')
    data=path.read_bytes()
    if len(data)>65536 or hashlib.sha256(data).hexdigest()!=pin:raise ValueError('Plan content pin mismatch')
    obj=json.loads(data);rows=obj.get('rows')
    if (obj.get('schema')!=plan.SCHEMA or obj.get('usage')!='exploratory development only, no training or evaluation'
        or obj.get('scientific_validation') is not False or obj.get('split_created') is not False
        or obj.get('pixels_fetched') is not False or not isinstance(rows,list) or len(rows)!=8
        or not (obj.get('future_structural_capacity_after') or {}).get('structurally_feasible')):
        raise ValueError('Invalid development plan')
    names=set();observers=set();photoids=set();cells=set();counts={}
    for row in rows:
        key=(row.get('name'),row.get('cell'))
        m=URL.fullmatch(row.get('original_url',''))
        ids=(row.get('observer'),row.get('observation'),row.get('photo'))
        w,h=row.get('width'),row.get('height')
        if (set(row)!={'observation','observer','name','day','photo','original_url','license','attribution','width','height','cell'}
            or m is None or not all(intake.positive(v) for v in ids) or int(m[1])!=row['photo']
            or row['observer'] in observers or row['photo'] in photoids or row['name'] not in plan.SPECIES
            or not isinstance(row['cell'],str) or not intake.positive(w) or not intake.positive(h)
            or min(w,h)<800 or w*h>registry.h.MAX_IMAGE_PIXELS
            or row['license'] not in intake.LICENSE_MAP or not registry.text(row['attribution'])
            or intake.calendar_day(row['day'])!=row['day']):
            raise ValueError('Invalid planned source identity')
        names.add(key[0]);cells.add(key[1]);observers.add(row['observer']);photoids.add(row['photo'])
        counts[key]=counts.get(key,0)+1
    if names!=set(plan.SPECIES) or len(cells)!=2 or len(counts)!=4 or set(counts.values())!={2}:
        raise ValueError('Plan no longer balanced')
    return obj

def source_metadata(row):
    req=Request(f'https://api.inaturalist.org/v1/observations/{row["observation"]}',
                headers={'User-Agent':'Finder public photographic source verification','Accept':'application/json'})
    with urlopen(req,timeout=35) as resp:
        b=resp.read(6*1024*1024+1)
    if len(b)>6*1024*1024:raise ValueError('Source response too large')
    result=json.loads(b)
    rs=result.get('results')
    if result.get('total_results')!=1 or not isinstance(rs,list) or len(rs)!=1:raise ValueError('Exact observation lookup failed')
    return rs[0]

def revalidate(row,raw):
    cell=next(c for c in pair.CELLS if c[0]==row['name'])
    projected,_=pair.project(cell,raw)
    if projected[:4]!=(row['observation'],row['name'],row['observer'],row['day']) or not projected[4] or row['photo'] not in projected[6]:
        raise ValueError('Exact current observation gate changed')
    choices=plan.photo_info(raw,projected)
    identity={k:v for k,v in row.items() if k!='cell'}
    if sum(p==identity for p in choices)!=1:raise ValueError('Photo-specific rights or attribution changed')
    return True

def open_exact(url,method):
    req=Request(url,method=method,headers={'User-Agent':'Finder licensed photo acquisition','Accept':'image/jpeg'})
    resp=urlopen(req,timeout=40)
    if resp.status!=200 or resp.geturl()!=url or resp.headers.get_content_type()!='image/jpeg':
        resp.close();raise ValueError('Original source type or address changed')
    return resp

def fetch_original(row):
    url=row['original_url']
    if URL.fullmatch(url) is None:raise ValueError('Destination is not permitted original')
    with open_exact(url,'HEAD') as h:
        length=h.headers.get('Content-Length')
        if not isinstance(length,str) or not length.isdecimal() or not 1<=int(length)<=MAX_BYTES:
            raise ValueError('Original byte bound unsupported')
        size=int(length)
    with open_exact(url,'GET') as r:raw=r.read(MAX_BYTES+1)
    if len(raw)!=size or raw[:3]!=b'\xff\xd8\xff':raise ValueError('Original bytes changed')
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!='JPEG' or im.size!=(row['width'],row['height']):raise ValueError('Original dimensions changed')
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:im.load()
    return raw

def exclusive(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data)

def acquire(manifest,pin,fetch=fetch_original,metadata=source_metadata):
    obj=read_plan(manifest,pin);root=manifest.parent
    folder=root/'originals';folder.mkdir(mode=0o700)
    result=[]
    # Exposure manifest itself is durable before any download. Treat even
    # the unreached candidates as excluded later; never auto-select replacements.
    for i,row in enumerate(obj['rows'],1):
        name=f'original-{i:02}.jpg'
        try:
            revalidate(row,metadata(row))
            raw=fetch(row);exclusive(folder/name,raw)
            result.append({'index':i,'file':name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),
                           'status':'source_metadata_revalidated_original_acquired'})
        except (OSError,ValueError,TypeError,KeyError,RuntimeError,AttributeError):
            result.append({'index':i,'status':'blocked_no_replacement'})
    private={'schema':'finder-diodon-exploratory-acquisition-v1','plan_sha256':pin,'results':result,
             'all_planned_groups_treated_as_exposed':True,'training_eligible':False,'scientific_validation':False}
    data=(json.dumps(private,sort_keys=True)+'\n').encode();exclusive(root/'acquisition.private.json',data)
    acquired=[r for r in result if 'bytes' in r]
    return {'schema':private['schema'],'plan_sha256':pin,'acquisition_sha256':hashlib.sha256(data).hexdigest(),
            'planned':len(result),'originals_acquired':len(acquired),'blocked':len(result)-len(acquired),
            'total_original_bytes':sum(r['bytes'] for r in acquired),'all_planned_groups_treated_as_exposed':True,
            'scientific_validation':False,'training_eligible':False,'split_created':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan',type=Path,required=True);p.add_argument('--sha256',required=True);args=p.parse_args()
    try:out=acquire(args.plan,args.sha256)
    except (OSError,ValueError,TypeError,KeyError,RuntimeError,AttributeError):
        print('Pinned development acquisition blocked; no replacement candidates.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
