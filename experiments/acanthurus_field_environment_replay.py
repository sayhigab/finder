"""Replay declared field environment preflight on frozen older real photographs.

No gallery, encoder, documentary parser or pixel decoder is invoked. The
favorable declaration comparison is counterfactual, not predicted taxon.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
from unittest.mock import patch

from finder_audit import naso_field_views as private
from finder_audit import source_photo_upload as upload
import acanthurus_pre2024_multiview as multi


def guard(*_a,**_k):
    raise AssertionError('Unexpected downstream access')


def run(root):
    counters=Counter(); actual=Counter(); counterfactual=Counter(); bound=Counter()
    options=dict(root=root,registry='not-accessed.json',registry_pin='a'*64,
                 boxes='not-accessed-boxes.json',boxes_pin='b'*64,holds_file='not-accessed-holds.json',holds_pin='c'*64,
                 dino_weights='not-accessed.safetensors',dino_config='not-accessed-config.json',bio_weights='not-accessed.bin',
                 bio_config='not-accessed-bio.json',knowledge=root,ledger=root/'not-accessed-ledger.json',ledger_pin='d'*64,
                 corpus_pin='e'*64,usage=upload.r.USAGE)
    with private._root_fd(root) as fd:
        plan=json.loads(multi.read_pin(fd,'plan.json',multi.PLAN))
        media=json.loads(multi.read_pin(fd,'media.json',multi.MEDIA));mapping=json.loads(multi.read_pin(fd,'blind-map.json',multi.MAPPING))
        review=multi.review_rows(json.loads(multi.read_pin(fd,'review.json',multi.REVIEW)),mapping)
        if len(media)!=31 or len(review)!=31 or len(plan['groups'])!=11:raise ValueError('Frozen review support changed')
        with patch.object(upload.v,'_image',guard),patch.object(upload.binding,'source_policy',guard),patch.object(upload.binding,'verify_pixels',guard),patch.object(upload.dual,'run',guard),patch.object(upload.context,'from_receipt_bytes',guard):
            for m in media:
                if m['status']!='available':raise ValueError('Unexpected unavailable replay photo')
                r=review[m['token']];raw=multi.read_pin(fd,m['file'],m['sha256'])
                if len(raw)!=m['bytes']:raise ValueError('Media size changed')
                env={'underwater':'natural_underwater','surface_uncertain':'surface_uncertain','other':'other','unclear':'unknown'}[r['modality']]
                focal={'yes':'unambiguous','no':'context_only','uncertain':'unknown'}[r['focal']]
                # Marker and box were not reviewed or recorded, never invent them.
                out=upload.run(raw,focal,r['pose'],'unknown',None,field_environment=env,query_pin=m['sha256'],**options)
                if out['query'] is not None or out['identified_taxon'] is not None or out['intake']['query_rights_preflight_checked'] or out['intake']['field_capture']['field_environment_verified']:
                    raise AssertionError('Unexpected escalation of authority')
                actual[out['reason']]+=1;counters['actual_abstentions']+=1
                if env!='natural_underwater':
                    # Geometry/focal declarations deliberately favorable; do
                    # not claim they were observed or that legacy geometry passed.
                    if upload.declaration_reason('unambiguous','lateral','absent',(0,0,1000,1000)) is not None:raise AssertionError('Legacy declaration changed')
                    q=upload.run(raw,'unambiguous','lateral','absent',(0,0,1000,1000),field_environment=env,query_pin=m['sha256'],**options)
                    counterfactual[q['reason']]+=1
                    source=next(v for g in plan['groups'] for v in g['views'] if v['token']==m['token'])
                    q=upload.run(raw,'unambiguous','lateral','absent',(0,0,1000,1000),field_environment='natural_underwater',source_environment=env,
                        source_raw=raw,source_pin=m['sha256'],source_rect=(0,0,source['width'],source['height']),source_focal='unambiguous',query_pin=m['sha256'],**options)
                    if q['intake']['source_crop_provenance']!='original_context_not_checked_due_to_environment':raise AssertionError('Unverified crop became verified')
                    bound[q['reason']]+=1
                elif multi.is_usable(r):
                    # Only the declared marker is favorable here, missing box
                    # is real. This cannot call a detector or retrieval.
                    q=upload.run(raw,focal,r['pose'],'absent',None,field_environment=env,query_pin=m['sha256'],**options)
                    counters['usable_review_still_needs_manual_box']+=q['reason']=='manual_focal_box_required'
    return {'schema':'finder-field-environment-replay-v1','plan_sha256':multi.PLAN,'review_sha256':multi.REVIEW,'media_sha256':multi.MEDIA,'counters':dict(counters),
            'actual_declared_review_reasons':dict(actual),'counterfactual_nonnatural_favorable_geometry_declaration_reasons':dict(counterfactual),
            'counterfactual_bound_source_nonnatural_reasons':dict(bound),'pixel_decoder_called':False,'gallery_called':False,'encoder_called':False,'same_individual_verified':False,'scientific_validation':False}


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--root',type=Path,required=True)
    print(json.dumps(run(a.parse_args().root),sort_keys=True,indent=2))
