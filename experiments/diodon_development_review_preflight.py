"""Prepare anonymous review previews; screen exact and perceptual copies.

Private plan and acquired original digests must be verified first. No model
outputs or accepted positives, no comparison with held/unknown test pixels.
"""
import argparse
from itertools import combinations
import hashlib
import io
import json
from pathlib import Path
import sys
from PIL import Image,ImageOps
from experiments import diodon_development_intake_acquire as acquire
from finder_audit import near_duplicates as near
from finder_audit import source_photo_query_copy_guard as guard

DOCS={
'ref-a.jpeg':'f1c989ef1cf8acc43e174d8e1726a9c66c79c6e163d8b3e7dd415c2f8ca35f84',
'ref-b.jpeg':'841a08b200f658445eaa7c408075deee0eefa4ec5002f2c8aed0c1d562c3d595',
'middlegrounds-ref.jpeg':'6db8e7c1dd5f7b9aa733c892388ab53ac300cf13a00e4fa078f6399e3d0b7d8f',
'scan-c.png':'7bb3f646535e0528fa44d569cccc3e51ada4e09f70693d3a01706ba39f51e837',
'scan-d.png':'e7130903fe96bc4377dc087b5e86797990dea40d9e0b3686c77e29c074c510da'}
def digest(b):return hashlib.sha256(b).hexdigest()

def image(raw):
    with Image.open(io.BytesIO(raw)) as im:
        im.load();return ImageOps.exif_transpose(im).convert('RGB')
def fingerprints(im):
    mirror=ImageOps.mirror(im)
    return ([near.difference_hash(im),near.difference_hash(mirror)],
            [near.perceptual_hash(im),near.perceptual_hash(mirror)],guard.fingerprints(im))
def compare(a,b):
    da,pa,ga=a;db,pb,gb=b
    dd=min((x^y).bit_count() for x in da for y in db)
    pd=min((x^y).bit_count() for x in pa for y in pb)
    return dd,pd,guard.hash_candidate(ga,gb)

def load_origins(root,plan_pin,acq_pin):
    plan=acquire.read_plan(root/'plan.private.json',plan_pin)
    acqroot=root/'acquisition.private.json';raw=acqroot.read_bytes()
    if acqroot.is_symlink() or acqroot.stat().st_mode&0o077 or digest(raw)!=acq_pin:
        raise ValueError('Private acquisition pin mismatch')
    result=json.loads(raw);records=result.get('results')
    if (result.get('schema')!='finder-diodon-exploratory-acquisition-v1' or result.get('plan_sha256')!=plan_pin
        or result.get('training_eligible') is not False or result.get('scientific_validation') is not False
        or not isinstance(records,list) or len(records)!=len(plan['rows'])
        or sorted(r.get('index') for r in records)!=list(range(1,len(plan['rows'])+1))):
        raise ValueError('Unexpected acquisition result')
    origins=[]
    for r in records:
        if r.get('status') in ('blocked_no_replacement','not_retrieved_preview_not_accepted'):continue
        n=r['index'];filename=f'original-{n:02}.jpg'
        if r.get('file')!=filename or r.get('status')!='source_metadata_revalidated_original_acquired':raise ValueError('Unverified original state')
        f=root/'originals'/filename
        if f.is_symlink() or f.stat().st_mode&0o077:raise ValueError('Unprotected original')
        b=f.read_bytes()
        if len(b)!=r.get('bytes') or len(b)>acquire.MAX_BYTES or digest(b)!=r.get('sha256'):raise ValueError('Original pin mismatch')
        row=plan['rows'][n-1]
        with Image.open(io.BytesIO(b)) as im:
            if im.size!=(row['width'],row['height']) or im.format!='JPEG':raise ValueError('Original file changed')
        im=image(b);origins.append((n,digest(b),im,fingerprints(im)))
    return plan,origins

def run(root,plan_pin,acq_pin,docroot,prior_root=None,prior_plan_pin=None,prior_acq_pin=None):
    plan,origins=load_origins(root,plan_pin,acq_pin)
    previous=[];docs=[]
    v2=plan['schema']==acquire.SCHEMA_V2
    if v2:
        if prior_root is None or prior_plan_pin!=plan['wave1_plan_sha256'] or prior_acq_pin is None:
            raise ValueError('Wave2 requires previous development source pins')
        old,previous=load_origins(prior_root,prior_plan_pin,prior_acq_pin)
        if old['schema']!=acquire.plan.SCHEMA or any(
            {r[k] for r in old['rows']}&{r[k] for r in plan['rows']}
            for k in ('observer','observation','photo')):
            raise ValueError('Overlapping development exposures')
    elif any(x is not None for x in (prior_root,prior_plan_pin,prior_acq_pin)):
        raise ValueError('Unexpected prior development source')
    for name,pin in DOCS.items():
        f=docroot/name;b=f.read_bytes()
        if f.is_symlink() or digest(b)!=pin:raise ValueError('Documentary reference changed')
        im=image(b);docs.append((name,pin,fingerprints(im)))
    review=root/'review';review.mkdir(mode=0o700)
    rows=[];pairs=[];counts={'new_new_pairs':0,'new_documentary_pairs':0,'exact_candidates':0,'dhash_or_phash_candidates':0,'transformed_candidates':0}
    if v2:counts['new_prior_development_pairs']=0
    def check(x,y,typ):
        dd,pd,trans=compare(x[-1],y[-1]);exact=x[1]==y[1]
        counts[typ]+=1;counts['exact_candidates']+=bool(exact);counts['dhash_or_phash_candidates']+=bool(dd<=8 or pd<=8);counts['transformed_candidates']+=bool(trans)
        if exact or dd<=8 or pd<=8 or trans:pairs.append({'first':str(x[0]),'second':str(y[0]),'scope':typ,'exact':exact,'dhash_min':dd,'phash_min':pd,'transformed':trans})
    for a,b in combinations(origins,2):check(a,b,'new_new_pairs')
    for a in origins:
        for b in docs:check(a,b,'new_documentary_pairs')
        for b in previous:check(a,b,'new_prior_development_pairs')
    for q,(n,sha,im,_) in enumerate(sorted(origins,key=lambda o:digest((plan_pin+o[1]).encode())),1):
        blind=f'Q{q:02}.png';im.thumbnail((1200,1200),Image.Resampling.LANCZOS)
        stream=io.BytesIO();im.save(stream,format='PNG');b=stream.getvalue()
        acquire.exclusive(review/blind,b)
        rows.append({'blind_file':blind,'source_index':n,'source_sha256':sha,'preview_sha256':digest(b),'preview_width':im.width,'preview_height':im.height})
    private={'schema':'finder-diodon-development-blind-review-v1','plan_sha256':plan_pin,'acquisition_sha256':acq_pin,
             'rows':rows,'copy_candidates':pairs,'counts':counts,'scientific_validation':False,'model_eligible':False}
    if v2:private.update(schema='finder-diodon-development-blind-review-v2',prior_plan_sha256=prior_plan_pin,prior_acquisition_sha256=prior_acq_pin)
    b=(json.dumps(private,sort_keys=True)+'\n').encode();acquire.exclusive(root/'review.private.json',b)
    return {'schema':private['schema'],'review_manifest_sha256':digest(b),'review_assets':len(rows),'documentary_references':len(docs),
            **counts,'geometry_screen_performed':False,'independence_certified':False,'model_eligible':False,'scientific_validation':False}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--private-root',type=Path,required=True);p.add_argument('--plan-sha256',required=True);p.add_argument('--acquisition-sha256',required=True);p.add_argument('--documentary-root',type=Path,required=True)
    p.add_argument('--prior-root',type=Path);p.add_argument('--prior-plan-sha256');p.add_argument('--prior-acquisition-sha256')
    a=p.parse_args()
    try:out=run(a.private_root,a.plan_sha256,a.acquisition_sha256,a.documentary_root,a.prior_root,a.prior_plan_sha256,a.prior_acquisition_sha256)
    except (ValueError,TypeError,KeyError,OSError,RuntimeError,AttributeError):
        print('Blind preview preflight blocked; no evaluation labels.',file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
