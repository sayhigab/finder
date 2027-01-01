"""Bounded cross-publisher copy screen; CC BY 2.0 display photos, no promotion."""
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from experiments.acanthurus_historical_satellite_compare import ARCHIVES,REG,HOLD,MANIFEST,digest,pin,manifest_rows
from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_query_copy_guard as guard, source_photo_rights_hold as rights

DISPLAY = (
    ('reef1725-display.jpg','822211d6ffea1ed4750c5339f93c77f70bf7242471340edc95dc8d93a49afa82',(1024,768),'single_species_caption_school_context'),
    ('reef1580-display.jpg','2a32b6d511732b0cf6a2edc37d07911c6fb9d1b4ab58e3758e9f9cd0023c22bb',(1024,708),'mixed_species_caption_no_individual_link'),
)
PR_RGB = (
    ('X.png','4dbba68a1246f49929feefcb6d65e72e814ec1167412e382513c6577e85406be'),
    ('Y.png','2e4c954ba3aab3e909f703e82f4894a363cb9b3fc06e2f03588dcf01b6593731'),
    ('Z.png','a964e67c58c1ca7c3fc3cbc47f5c449848f6bf97dc193dc9ac1f2efe22a3e708'),
)

def load(path,sha):
    raw=path.read_bytes()
    if digest(raw)!=sha:
        raise ValueError('Photo pin mismatch')
    return v._image(raw)


def run(source,bank,pr):
    with ExitStack() as stack:
        zs={}
        for name,sha in list(ARCHIVES.items())[:3]:
            path=bank/name
            if digest(path.read_bytes())!=sha:
                raise ValueError('Bank archive pin mismatch')
            zs[name]=stack.enter_context(ZipFile(path))
        meta=zs['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        rows=manifest_rows(meta,'registry16.json',REG)['rows']
        held=rights.linked_digital_tokens(rows,rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,rows))
        loc={x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        hashes=[];skipped=0
        for row in rows:
            if row['record_id'] in held or row['rights_state']!='verified_declared':
                continue
            item=loc[row['file']];raw=pin(zs[item['archive']],item['entry'],row['sha256'])
            if len(raw)!=row['bytes']:
                raise ValueError('Bank asset size mismatch')
            try: im=v._image(raw)
            except h.NasoFieldError:
                skipped+=1;continue
            hashes.append(guard.fingerprints(im))
        previous=[guard.fingerprints(load(pr/name,sha)) for name,sha in PR_RGB]
        displayed=[];results=[]
        for name,sha,size,disposition in DISPLAY:
            im=load(source/name,sha)
            if im.size!=size:
                raise ValueError('Display dimensions mismatch')
            f=guard.fingerprints(im);displayed.append(f)
            results.append({'asset':name,'display_sha256':sha,'display_dimensions':list(size),
                            'disposition':disposition,'exact_registry_bytes':sum(r['sha256']==sha for r in rows),
                            'bank_hash_candidates':sum(guard.hash_candidate(f,g) for g in hashes),
                            'previous_noaa_hash_candidate_count':sum(guard.hash_candidate(f,g) for g in previous)})
        return {'schema':'finder-noaa-flickr-documentary-v1','registry_sha256':REG,'holds_sha256':HOLD,
                'registry_records':len(rows),'bank_decodable_references':len(hashes),'held_assets_not_decoded':len(held),
                'unsupported_nonheld_assets_not_compared':skipped,'prior_noaa_assets_compared':len(previous),
                'display_results':results,'pair_hash_candidate':guard.hash_candidate(*displayed),
                'original_capture_bytes':False,'geometry_compared':False,'confirmed_duplicates':False,
                'gallery_promotion':False,'training_performed':False,'independence_certified':False,'scientific_validation':False}


if __name__=='__main__':
    print(json.dumps(run(*(Path(p) for p in sys.argv[1:])),indent=2,sort_keys=True,allow_nan=False))
