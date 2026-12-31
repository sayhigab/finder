"""Offline aggregate comparison of three frozen BOLD development photos.

Requires the exact authorized private archives; never publishes paths, pixels,
source identifiers or digests of individual photographs. Held media is checked
only by exact digest, without image format inspection or decoding. The hash
screen is not geometry or independence certification.
"""
import argparse
from contextlib import ExitStack
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile
from PIL import Image, ImageOps
from finder_audit import near_duplicates as n
from finder_audit import source_photo_query_copy_guard as guard
from finder_audit import source_photo_rights_hold as holds
from experiments.acanthurus_historical_satellite_compare import (
    ARCHIVES, HOLD, MANIFEST, REG, SAT_PINS, digest, pin, manifest_rows)

NEW = {
    'Finder-BOLD-coeruleus-controlled-development.zip': 'e77515afe219ebe7b14f7f35e541790ad9d596fd4f52c142c89b907bcacbdf0f',
    'Finder-BOLD-chirurgus-controlled-and-review-addendum.zip': '9342f82fecf04820045a53a9cb24f753aed989f8785d593ddb65f0ab9c3bc448',
}


def fingerprint(raw):
    with Image.open(io.BytesIO(raw)) as im:
        oriented = ImageOps.exif_transpose(im).convert('RGB')
    mirrored = ImageOps.mirror(oriented)
    return ([(n.difference_hash(x), n.perceptual_hash(x)) for x in (oriented,mirrored)],
            guard.fingerprints(oriented))


def distance(a,b):
    return tuple(min((x[i]^y[i]).bit_count() for x in a for y in b) for i in (0,1))


def combine(ref, new):
    comparisons=[(a,b) for a in new for b in ref]
    comparisons += [(new[i],new[j]) for i in range(len(new)) for j in range(i+1,len(new))]
    if not comparisons:
        raise ValueError('No actual comparisons')
    stats=[distance(a[0],b[0]) for a,b in comparisons]
    return {'whole_mirror_threshold':8,'whole_mirror_candidates':sum(min(x)<=8 for x in stats),
            'dhash_min':min(x[0] for x in stats),'phash_min':min(x[1] for x in stats),
            'transformed_guard_threshold':guard.THRESHOLD,
            'transformed_candidates':sum(guard.hash_candidate(a[1],b[1]) for a,b in comparisons)}


def run(folder):
    with ExitStack() as stack:
        zs={}
        for name,sha in {**ARCHIVES,**NEW}.items():
            path=folder/name
            if digest(path.read_bytes())!=sha:
                raise ValueError('Private archive pin mismatch')
            zs[name]=stack.enter_context(ZipFile(path))
        meta=zs['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        rows=manifest_rows(meta,'registry16.json',REG)['rows']
        if len(rows)!=85:
            raise ValueError('Frozen reference count changed')
        hold=holds.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,rows)
        linked=holds.linked_digital_tokens(rows,hold)
        if len(linked)!=1:
            raise ValueError('Declared rights hold changed')
        loc={x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        if len(loc)!=85:
            raise ValueError('Restore manifest count mismatch')
        refs=[];source=[]
        for row in rows:
            item=loc[row['file']]
            raw=pin(zs[item['archive']],item['entry'],row['sha256'])
            if item['sha256']!=row['sha256'] or item['bytes']!=row['bytes'] or len(raw)!=row['bytes']:
                raise ValueError('Reference byte identity mismatch')
            source.append((row['sha256'],row['asset_url']))
            if row['record_id'] in linked:
                continue  # Never decode or inspect image format of held data.
            refs.append(fingerprint(raw))
        for name,sha in zip(list(ARCHIVES)[-2:],SAT_PINS):
            sat=manifest_rows(zs[name],'registry1.json',sha)['rows']
            for row in sat:
                if row['rights_state']!='verified_declared':
                    raise ValueError('Satellite rights changed')
                raw=pin(zs[name],row['file'],row['sha256'])
                if len(raw)!=row['bytes']:
                    raise ValueError('Satellite byte count mismatch')
                source.append((row['sha256'],row['asset_url']));refs.append(fingerprint(raw))
        if len(source)!=97 or len(refs)!=96:
            raise ValueError('Frozen crossbank changed')
        new=[];exact=0;asset=0
        for name in NEW:
            z=zs[name];records=json.loads(z.read('retrieved.private.json'))
            if isinstance(records,dict):
                records=[records]
            for r in records:
                raw=pin(z,r['token']+'.jpg',r['sha256'])
                if len(raw)!=r['bytes'] or not r['development_only']:
                    raise ValueError('New source identity/purpose mismatch')
                exact+=any(r['sha256']==sha for sha,_ in source)
                asset+=any(r['source_asset']==url for _,url in source)
                source.append((r['sha256'],r['source_asset']));new.append(fingerprint(raw))
        if len(new)!=3:
            raise ValueError('Frozen candidate count changed')
        return {'schema':'finder-bold-controlled-crossbank-v1','reference_declared':97,
                'decoded':len(refs),'held_digest_only':len(linked),'held_decode':0,
                'new_photos':len(new),'prior_comparisons':len(refs)*len(new),'new_pair':3,
                'sha_matches':exact,'asset_matches':asset,'geometry_run':False,
                'independence_certified':False,'model_eligible':False,**combine(refs,new)}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--archives',type=Path,required=True)
    try:
        result=run(p.parse_args(argv).archives)
    except (ValueError,KeyError,TypeError,OSError,RuntimeError):
        print('Crossbank replay blocked: archive, expected byte identity or purpose mismatch.',file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2));return 0


if __name__=='__main__':
    raise SystemExit(main())
