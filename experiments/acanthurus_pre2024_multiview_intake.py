"""Retain exact-new reviewed views in a separate, non-inference registry."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
from finder_audit import naso_field_views as private
from finder_audit import naso_field_head as h
from finder_audit import source_photo_registry as reg
from finder_audit import source_photo_crossbank as cross
from finder_audit import source_photo_components as comp
from finder_audit import source_photo_rights_hold as rights
from finder_audit import source_photo_provenance_leads as prov
import acanthurus_pre2024_multiview as multi

OLD=(('Finder-Acanthurus-bank16-snapshot-metadata.zip','258bb999a022bb0860f68565fadf6d66f504e452852476c652df9e65d36c5c60','registry16.json','4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6'),
     ('Finder-Acanthurus-bahianus-pre2024-development.zip','da23a159127cb463caa996451cd8f8b31cc72636457a2672c301084c768c7e52','registry1.json','f0612a98d790f731c0e8c847a6f6fef05cd1f805583874cb366e38a949f9cc7e'),
     ('Finder-Acanthurus-chirurgus-coeruleus-pre2024-development.zip','f12b6d39477e6ca12f7d278e46558148bcd84c00aac8d6908a7b9b28e69681f2','registry1.json','56d18d0d2417e2ba9d68beb08593ffc9b938dc77b23d927e3494245fbf433379'))
HOLD='31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839'


def old_rows(folder):
    rows=[]; held=set()
    for ix,(name,sha,registry,pin) in enumerate(OLD):
        path=folder/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('Reference archive mismatch')
        with ZipFile(path) as z:
            b=z.read(registry)
            if hashlib.sha256(b).hexdigest()!=pin:raise ValueError('Reference registry mismatch')
            obj=json.loads(b); current=obj['rows']
            for row in current:reg.check_row(row)
            if ix==0:
                hb=z.read('rights-hold-registry16.json')
                if hashlib.sha256(hb).hexdigest()!=HOLD:raise ValueError('Rights hold pin mismatch')
                held=rights.linked_digital_tokens(current,rights.read_holds(hb,pin,current))
            rows.extend(current)
    if len(rows)!=97 or len(held)!=1:raise ValueError('Prior cohort changed')
    return rows,held


def make_row(group,view,media,review):
    origin=f'https://www.inaturalist.org/observations/{group["observation_id"]}'
    if multi.is_usable(review):mod='natural_underwater'
    elif review['modality']=='underwater' and review['focal']!='yes':mod='natural_underwater_school_context'
    else:mod='unknown'
    visible=[x for x in multi.FLAGS if review[x]]
    missing=[x for x in multi.FLAGS if not review[x]]
    row={'record_id':'mv-'+view['token'],'file':media['file'],'sha256':media['sha256'],'bytes':media['bytes'],
        'source_page':origin,'asset_url':view['original_url'],'document_url':None,'document_sha256':None,'document_page':None,'panel':None,
        'photo_credit':view['source_attribution'],'license':'CC-BY-4.0','license_url':'https://creativecommons.org/licenses/by/4.0/',
        'license_evidence':'Per-photo CC BY iNaturalist declaration, matching GBIF individual media ID and CC BY 4.0 creator; both consulted before downloading.',
        'rights_evidence_url':origin,'rights_state':'verified_declared','taxon':{'name':'Acanthurus '+group['species'],'rank':'species','reference':'iNaturalist community and GBIF mirror, pre2024','basis':'community_label'},
        'modality':mod,'source_event':origin,'voucher':None,'capture_group':None,'duplicate_group':None,
        'reviews':[{'reviewer':'mv-blind-sequential-one','method':'ai_assisted','observations':f'Fixed 768 px appearance review; modality {review["modality"]}; focal {review["focal"]}; pose {review["pose"]}; visually accessible regions only: '+(', '.join(visible) if visible else 'none declared')+'.','unknowns':['focal individual identity and group independence','source-stated species not expert authenticated','anatomical states and missing regions not verified',*missing]}]}
    reg.check_row(row);return row


def run(root,archives,output):
    olds,held=old_rows(archives); prior={r['sha256'] for r in olds};prior_ids={prov.photo_id(r[k]) for r in olds for k in ('asset_url','source_page')}-{None};held_ids={prov.photo_id(r[k]) for r in olds if r['record_id'] in held for k in ('asset_url','source_page')}-{None};held_sha={r['sha256'] for r in olds if r['record_id'] in held}
    with private._root_fd(root) as fd:
        plan=json.loads(multi.read_pin(fd,'plan.json',multi.PLAN));media={r['token']:r for r in json.loads(multi.read_pin(fd,'media.json',multi.MEDIA))};review=multi.review_rows(json.loads(multi.read_pin(fd,'review.json',multi.REVIEW)),json.loads(multi.read_pin(fd,'blind-map.json',multi.MAPPING)));rows=[]
        for g in plan['groups']:
            for v in g['views']:
                m=media[v['token']];pid=prov.photo_id(v['original_url'])
                if m['status']!='available' or m['sha256'] in held_sha or pid in held_ids:raise ValueError('Held or unavailable source is excluded')
                if m['sha256'] in prior:continue
                if pid in prior_ids:raise ValueError('Known original photo identity with different bytes needs reconciliation')
                rows.append(make_row(g,v,m,review[v['token']]))
        if len(rows)!=20 or len({r['sha256'] for r in rows})!=20:raise ValueError('Unexpected exact-new support')
        batch={'schema':reg.BATCH,'usage':reg.USAGE,'rows':sorted(rows,key=lambda r:r['record_id'])};b=(h._canonical(batch)+'\n').encode('utf-8');bp=h._digest(b)
        if private._exists_at(fd,'multiview-intake-batch.json'):
            if private._private_read(fd,'multiview-intake-batch.json',reg.MAX_JSON,'existing batch')!=b:raise ValueError('Existing batch differs')
        else:reg.output_file(fd,'multiview-intake-batch.json',b)
    receipt=reg.run(SimpleNamespace(private_root=root,batch='multiview-intake-batch.json',batch_sha256=bp,previous=None,previous_sha256=None,output=output))
    merged=comp.components(olds+rows,comp.CURRENT_POLICY);old_components={merged[r['record_id']] for r in olds};nc={merged[r['record_id']] for r in rows};
    c=cross.compare(olds,rows)
    return {'schema':'finder-acan-multiview-new-byte-registry-v1','plan_sha256':multi.PLAN,'media_sha256':multi.MEDIA,'review_sha256':multi.REVIEW,'batch_sha256':bp,'intake':receipt,
            'crossbank_exact_screen':c,'modality_counts':dict(Counter(x['modality'] for x in rows)),
            'new_rows_joining_prior_provenance_components':sum(merged[r['record_id']] in old_components for r in rows),
            'new_rows_distinct_provenance_components':len(nc),'new_components_unmatched_to_prior':len(nc-old_components),
            'prior_rows':len(olds),'gallery_promotion':False,'model_eligible':False,'training_performed':False,'scientific_validation':False,'independence_certified':False}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--archives',type=Path,required=True);parser.add_argument('--output',required=True)
    a=parser.parse_args();print(json.dumps(run(a.root,a.archives,a.output),sort_keys=True,indent=2))
