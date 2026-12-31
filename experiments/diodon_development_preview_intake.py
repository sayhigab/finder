"""Wave2 previews first; an exact V2 review replay is required for originals.

This is a development-only acquisition workflow, not a classifier or an
independent evaluation. Only pinned source derivatives may be acquired;
all planned groups remain exposed, including failures. No replacement wave.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import sys
from PIL import Image,ImageOps
from experiments import diodon_development_intake_acquire as acq
from finder_audit import source_photo_preview_gate as gate

PREVIEW_SCHEMA='finder-diodon-exploratory-preview-acquisition-v1'
MAP_SCHEMA='finder-diodon-exploratory-preview-map-v1'
MAX_PREVIEW_BYTES=6*1024*1024
MAX_EDGE=2048

def digest(raw):return hashlib.sha256(raw).hexdigest()

def private_dir(path):
    s=path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise ValueError('Preview directory is not private')
    return path

def read_private(path,limit,pin=None):
    private_dir(path.parent)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077 or s.st_nlink!=1 or s.st_size>limit:
            raise ValueError('Preview input not private or bounded')
        raw=f.read(limit+1)
    if len(raw)>limit or (pin is not None and digest(raw)!=pin):
        raise ValueError('Preview input pin mismatch')
    return raw

def fetch_derivative(row):
    match=acq.URL.fullmatch(row['original_url'])
    if match is None:raise ValueError('Invalid original source identity')
    url=f'https://inaturalist-open-data.s3.amazonaws.com/photos/{match[1]}/large.{match[2]}'
    with acq.open_exact(url,'HEAD') as h:
        n=h.headers.get('Content-Length')
        if not isinstance(n,str) or not n.isdecimal() or not 1<=int(n)<=MAX_PREVIEW_BYTES:
            raise ValueError('Preview byte bound unsupported')
        size=int(n)
    with acq.open_exact(url,'GET') as r:raw=r.read(MAX_PREVIEW_BYTES+1)
    if len(raw)!=size or raw[:3]!=b'\xff\xd8\xff':raise ValueError('Preview bytes changed')
    return raw

def decoded_derivative(raw,row):
    if not isinstance(raw,bytes) or not 1<=len(raw)<=MAX_PREVIEW_BYTES:
        raise ValueError('Invalid derivative bytes')
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!='JPEG' or getattr(im,'n_frames',1)!=1 or min(im.size)<=0 or max(im.size)>MAX_EDGE:
            raise ValueError('Invalid derivative dimensions or format')
        old=sorted((row['width'],row['height']));new=sorted(im.size)
        if new[0]>old[0] or new[1]>old[1]:
            raise ValueError('Unexpected derivative enlargement')
        # Source derivative may rotate due to EXIF, but not become a different
        # crop. Allow a small integer rounding discrepancy at reduced resolution.
        if abs(new[0]/new[1]-old[0]/old[1])>.015:
            raise ValueError('Unexpected derivative aspect ratio')
        dims=im.size;im.load();view=ImageOps.exif_transpose(im).convert('RGB')
    view.thumbnail((1200,1200),Image.Resampling.LANCZOS)
    buf=io.BytesIO();view.save(buf,'PNG')
    return dims,buf.getvalue(),view.size

def acquire_previews(manifest,pin,prior_plan,fetch=fetch_derivative,metadata=acq.source_metadata):
    obj=acq.read_plan(manifest,pin);root=manifest.parent
    if obj['schema']!=acq.SCHEMA_V2:raise ValueError('Preview-first intake only accepts wave2')
    acq.require_prior(obj,prior_plan)
    private_dir(root)
    folder=root/'preview-derivatives';review=root/'preview-review'
    folder.mkdir(mode=0o700);review.mkdir(mode=0o700)
    result=[];accepted=[]
    for i,row in enumerate(obj['rows'],1):
        try:
            acq.revalidate(row,metadata(row),acq.MODE_V2)
            raw=fetch(row);dims,png,display=decoded_derivative(raw,row)
            name=f'preview-{i:02}.jpg';acq.exclusive(folder/name,raw)
            sha=digest(raw)
            result.append({'index':i,'status':'source_metadata_revalidated_derivative_acquired',
                'file':name,'sha256':sha,'bytes':len(raw),'width':dims[0],'height':dims[1]})
            accepted.append((i,sha,png,display))
        except (OSError,ValueError,TypeError,KeyError,RuntimeError,AttributeError):
            result.append({'index':i,'status':'blocked_no_replacement'})
    manifest={'schema':PREVIEW_SCHEMA,'plan_sha256':pin,'results':result,
              'all_planned_groups_treated_as_exposed':True,'original_acquisition_performed':False,
              'scientific_validation':False}
    raw=(json.dumps(manifest,sort_keys=True)+'\n').encode();ap=digest(raw)
    acq.exclusive(root/'preview-acquisition.private.json',raw)
    mapping=[]
    for q,(i,sha,png,display) in enumerate(sorted(accepted,key=lambda x:digest((pin+x[1]).encode())),1):
        name=f'Q{q:02}.png';acq.exclusive(review/name,png)
        mapping.append({'record_id':f'Q{q:02}','blind_file':name,'source_index':i,'source_derivative_sha256':sha,
                        'preview_sha256':digest(png),'preview_bytes':len(png),'width':display[0],'height':display[1]})
    mapobj={'schema':MAP_SCHEMA,'plan_sha256':pin,'preview_acquisition_sha256':ap,'rows':mapping}
    raw=(json.dumps(mapobj,sort_keys=True)+'\n').encode()
    acq.exclusive(root/'preview-review-map.private.json',raw)
    return {'schema':PREVIEW_SCHEMA,'plan_sha256':pin,'preview_acquisition_sha256':ap,'preview_map_sha256':digest(raw),
            'planned':len(result),'previews_acquired':len(accepted),'blocked':len(result)-len(accepted),
            'derivative_bytes':sum(x.get('bytes',0) for x in result),'all_planned_groups_treated_as_exposed':True,
            'original_acquisition_performed':False,'scientific_validation':False}

def authorized_originals(root,obj,plan_pin,acq_pin,map_pin,gate_pin,selection_pin):
    private_dir(root);folder=private_dir(root/'preview-derivatives');review=private_dir(root/'preview-review')
    result=json.loads(read_private(root/'preview-acquisition.private.json',65536,acq_pin))
    records=result.get('results')
    if (result.get('schema')!=PREVIEW_SCHEMA or result.get('plan_sha256')!=plan_pin
        or result.get('original_acquisition_performed') is not False or result.get('scientific_validation') is not False
        or not isinstance(records,list) or len(records)!=len(obj['rows'])
        or sorted(x.get('index') for x in records)!=list(range(1,len(obj['rows'])+1))):
        raise ValueError('Unexpected derivative acquisition manifest')
    acquired={}
    for r in records:
        if r.get('status')=='blocked_no_replacement':continue
        i=r['index'];name=f'preview-{i:02}.jpg'
        if r.get('status')!='source_metadata_revalidated_derivative_acquired' or r.get('file')!=name:
            raise ValueError('Unexpected derivative state')
        raw=read_private(folder/name,MAX_PREVIEW_BYTES,r.get('sha256'))
        if len(raw)!=r.get('bytes'):raise ValueError('Derivative byte mismatch')
        dims,png,display=decoded_derivative(raw,obj['rows'][i-1])
        if dims!=(r.get('width'),r.get('height')):raise ValueError('Derivative dimension mismatch')
        acquired[i]=(r,digest(png),len(png),display)
    mapping=json.loads(read_private(root/'preview-review-map.private.json',65536,map_pin))
    entries=mapping.get('rows')
    if (mapping.get('schema')!=MAP_SCHEMA or mapping.get('plan_sha256')!=plan_pin or mapping.get('preview_acquisition_sha256')!=acq_pin
        or not isinstance(entries,list) or not entries or len(entries)!=len(acquired)):
        raise ValueError('Preview map mismatch or no acquired previews')
    byid={};indices=set()
    expected_order=sorted(acquired,key=lambda idx:digest((plan_pin+acquired[idx][0]['sha256']).encode()))
    for i,m in enumerate(entries,1):
        key=f'Q{i:02}';blind=key+'.png';idx=m.get('source_index')
        if (m.get('record_id')!=key or m.get('blind_file')!=blind or idx not in acquired or idx in indices
            or idx!=expected_order[i-1]):
            raise ValueError('Invalid preview-source mapping')
        r,sha,n,dims=acquired[idx]
        if (m.get('source_derivative_sha256')!=r['sha256'] or m.get('preview_sha256')!=sha or m.get('preview_bytes')!=n
            or (m.get('width'),m.get('height'))!=dims):raise ValueError('Preview transformation does not match pinned derivative')
        indices.add(idx);byid[key]=m
    gate_raw=read_private(review/'manifest.private.json',gate.MAX_JSON,gate_pin)
    if json.loads(gate_raw).get('schema')!=gate.SCHEMA_V2:raise ValueError('Preview modality gate v2 required')
    rows=gate.manifest(gate_raw)
    if {r['record_id'] for r in rows}!=set(byid):raise ValueError('Gate omits or adds preview assets')
    selected=[]
    for row in rows:
        m=byid[row['record_id']]
        if (row['preview_file']!=m['blind_file'] or row['preview_sha256']!=m['preview_sha256']
            or row['preview_bytes']!=m['preview_bytes']):
            raise ValueError('Gate preview binding changed')
        raw=read_private(review/row['preview_file'],acq.MAX_BYTES,row['preview_sha256'])
        if len(raw)!=row['preview_bytes']:raise ValueError('Preview bytes changed')
        im=gate.v._image(raw)
        reason,box=gate.assess(im,row['reviews'])
        if reason=='accepted_preview':
            selected.append({'record_id':row['record_id'],'preview_sha256':row['preview_sha256'],'box':box})
    supplied=json.loads(read_private(review/'selection.private.json',gate.MAX_JSON,selection_pin))
    expected=gate.selection_manifest(gate_pin,selected,gate.SCHEMA_V2)
    if gate.h._canonical(supplied)!=gate.h._canonical(expected):
        raise ValueError('Preview selection does not reproduce V2 gate')
    return {byid[r['record_id']]['source_index'] for r in selected}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--plan',type=Path,required=True);p.add_argument('--sha256',required=True);p.add_argument('--prior-plan',type=Path,required=True)
    a=p.parse_args()
    try:out=acquire_previews(a.plan,a.sha256,a.prior_plan)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Pinned derivative acquisition blocked; no originals or replacement candidates.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
