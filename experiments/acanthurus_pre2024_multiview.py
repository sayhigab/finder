"""Observation-level visibility from preselected, blinded older development photos."""
import argparse
from collections import Counter
import hashlib
import io
import itertools
import json
from pathlib import Path

from PIL import Image, ImageOps
from finder_audit import naso_field_views as private
from finder_audit.near_duplicates import difference_hash, perceptual_hash

PLAN='9923b9f6692826e34b902cf41c53bc7908c068280810c3aa44eef0ee1d9efa21'
MEDIA='02f2c8e81b56bf5090bb092a9603eb8624cff4d8e4ce752b70dd6655fc422732'
MAPPING='30ec86e936e0366123e7df117c7031dcc4473740b03fd81df9b72b1fc020c6b4'
REVIEW='aca256c604280e721544e5cb1cd69c2eec14794b3861f4137eeab2eefb64c861'
RULES='5b8cf253e81ec44777ee424f9221b47a0f5e41991fd6c0d7f667f45922947d64'
FLAGS=('full_lateral','head_eye','flank_pattern','dorsal_margin','anal_margin','caudal_margin','peduncle_region','spine_groove')
MODES=('primary','first_two','all')


def read_pin(fd,name,pin,limit=32*1024*1024):
    raw=private._private_read(fd,name,limit,'pre2024 visibility artifact')
    if hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError('Private artifact pin mismatch')
    return raw


def is_usable(r):
    return r['modality']=='underwater' and r['focal']=='yes' and r['pose'] in ('lateral','oblique')


def review_rows(review,mapping):
    if (review.get('schema')!='finder-acan-multiview-blind-review-v1' or
        review.get('rule_sha256')!=RULES or review.get('blind_map_sha256')!=MAPPING or
        review.get('reader')!='single_ai_assisted_sequential_reader'):
        raise ValueError('Review protocol mismatch')
    by_blind={r['blind']:r for r in mapping}; out={}
    if len(by_blind)!=len(mapping) or len({r['token'] for r in mapping})!=len(mapping):
        raise ValueError('Duplicate blind mapping')
    for row in review['rows']:
        if (set(row)!=set(('blind','modality','focal','pose',*FLAGS)) or
            row['blind'] not in by_blind or row['modality'] not in ('underwater','surface_uncertain','other','unclear') or
            row['focal'] not in ('yes','no','uncertain') or row['pose'] not in ('lateral','oblique','other','unknown') or
            any(type(row[k]) is not int or row[k] not in (0,1) for k in FLAGS)):
            raise ValueError('Invalid review row')
        if (not is_usable(row) and any(row[k] for k in FLAGS)) or (row['spine_groove'] and not row['peduncle_region']) or (row['full_lateral'] and row['pose']!='lateral'):
            raise ValueError('Incompatible visibility flags')
        t=by_blind[row['blind']]['token']
        if t in out:raise ValueError('Duplicate review')
        out[t]=row
    if set(out)!={r['token'] for r in mapping}:raise ValueError('Incomplete blind review')
    return out


def view_union(views,review,media):
    seen=set(); flags=set();usable=0; n_views=0
    for t in views:
        if t not in media:raise ValueError('Missing planned view terminal status')
        r=media[t]
        if r['status']!='available' or r['sha256'] in seen:continue
        seen.add(r['sha256']);n_views+=1
        if r['sha256'] not in review:raise ValueError('Missing review for available unique bytes')
        q=review[r['sha256']];usable+=is_usable(q);flags.update(k for k in FLAGS if q[k])
    return {'flags':flags,'usable_views':usable,'distinct_views':n_views}


def summarize(groups,review,media):
    totals={mode:Counter() for mode in MODES}; gains=Counter(); per_species={}
    seen_tokens=set()
    for g in groups:
        rows=g['views']; ts=[v['token'] for v in rows]
        if len(ts)<2 or [v['ordinal'] for v in rows]!=list(range(1,len(ts)+1)) or len(set(ts))!=len(ts) or seen_tokens.intersection(ts):
            raise ValueError('Invalid frozen observation grouping')
        seen_tokens.update(ts)
        stages={'primary':view_union(ts[:1],review,media),'first_two':view_union(ts[:2],review,media),'all':view_union(ts,review,media)}
        species=per_species.setdefault(g['species'],{mode:Counter() for mode in MODES})
        for mode,d in stages.items():
            flags=d['flags'];c=Counter(groups=1,usable_group=int(d['usable_views']>0),usable_views=d['usable_views'],distinct_views=d['distinct_views'],flag_count=len(flags))
            c.update({k:int(k in flags) for k in FLAGS});totals[mode].update(c);species[mode].update(c)
        a,b,c=(stages[m] for m in MODES)
        if not a['flags']<=b['flags']<=c['flags']:raise AssertionError('Visibility coverage must be monotone')
        best=max(len(view_union([t],review,media)['flags']) for t in ts)
        gains.update(second_added_flags=len(b['flags']-a['flags']),second_groups_with_new_flags=int(bool(b['flags']-a['flags'])),
                     all_added_flags_vs_primary=len(c['flags']-a['flags']),all_groups_with_new_flags_vs_primary=int(bool(c['flags']-a['flags'])),
                     all_added_flags_vs_first_two=len(c['flags']-b['flags']),all_groups_with_new_flags_vs_first_two=int(bool(c['flags']-b['flags'])),
                     all_union_more_than_best_single_groups=int(len(c['flags'])>best))
    if seen_tokens!=set(media):raise ValueError('Media set differs from plan')
    return {'totals':{k:dict(v) for k,v in totals.items()},'gains':dict(gains),
            'by_nominal_species':{s:{k:dict(v) for k,v in modes.items()} for s,modes in per_species.items()}}


def pair_screen(hashes,groups):
    counts=Counter(within_observation_pairs=0,within_observation_candidates=0,between_observations_pairs=0,between_observations_candidates=0);tg={v['token']:g['group'] for g in groups for v in g['views']}
    for a,b in itertools.combinations(sorted(hashes),2):
        key='within_observation' if tg[a]==tg[b] else 'between_observations';counts[key+'_pairs']+=1
        # Candidate-only hash screen, including mirrored renditions.
        if any((x^xx).bit_count()<=8 and (y^yy).bit_count()<=8 for x,y in hashes[a] for xx,yy in hashes[b]):counts[key+'_candidates']+=1
    return dict(counts)


def run(root):
    with private._root_fd(root) as fd:
        plan=json.loads(read_pin(fd,'plan.json',PLAN));media=json.loads(read_pin(fd,'media.json',MEDIA));mapping=json.loads(read_pin(fd,'blind-map.json',MAPPING));review=json.loads(read_pin(fd,'review.json',REVIEW))
        groups=plan['groups'];mt={r['token']:r for r in media}
        if len(groups)!=11 or len(mt)!=31 or len(media)!=31:raise ValueError('Frozen support changed')
        blind=review_rows(review,mapping);by_hash={}; hashes={}; available={r['token']:r for r in mapping}
        for token,row in mt.items():
            if row['status']!='available':continue
            if row['file']!=token+'.jpg':raise ValueError('Photo filename binding changed')
            raw=read_pin(fd,row['file'],row['sha256'])
            if len(raw)!=row['bytes']:raise ValueError('Photo byte binding changed')
            if token in available:
                if available[token]['sha256']!=row['sha256'] or row['sha256'] in by_hash:raise ValueError('Blind mapping SHA mismatch')
                by_hash[row['sha256']]=blind[token]
            with Image.open(io.BytesIO(raw)) as src:
                im=ImageOps.exif_transpose(src).convert('RGB')
                hashes[token]=[(difference_hash(v),perceptual_hash(v)) for v in (im,ImageOps.mirror(im))]
        if len(mapping)!=len(by_hash) or set(by_hash)!={r['sha256'] for r in mt.values() if r['status']=='available'}:raise ValueError('Review does not cover distinct available bytes')
        result=summarize(groups,by_hash,mt)
        result['image_review_counts']={'available':len(hashes),'distinct_sha':len(by_hash),'usable':sum(is_usable(r) for r in by_hash.values()),'modality':dict(Counter(r['modality'] for r in by_hash.values())), 'focal':dict(Counter(r['focal'] for r in by_hash.values())),'prior_exact_digest_overlap':sum(r.get('matches_prior_digest',False) for r in mt.values()),'archive_reused':sum(r.get('source')=='verified_original_archive' for r in mt.values())}
        result['near_duplicate_screen']=pair_screen(hashes,groups)
    return {'schema':'finder-acan-pre2024-multiview-development-v1','plan_sha256':PLAN,'media_sha256':MEDIA,'blind_mapping_sha256':MAPPING,'review_sha256':REVIEW,'rules_sha256':RULES,'independence_certified':False,'same_individual_verified':False,'scientific_validation':False,'training_performed':False,'results':result}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(run(args.root),sort_keys=True,indent=2))
