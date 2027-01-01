"""Two coauthor publication panels: unknown congener, not an independent test."""
from contextlib import ExitStack
import io
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch
from zipfile import ZipFile
import unicodedata

import numpy as np
from PIL import Image
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows
from experiments.acanthurus_noaa_flickr_replay import DISPLAY, PR_RGB, load
from experiments.acanthurus_noaa_pr2010_source_replay import iou
from finder_audit import fish_dev_retrieval as d, naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_query_copy_guard as guard, source_photo_rights_hold as rights
from finder_audit import source_photo_registry as r, source_photo_retrieval as s, source_photo_palette as palette

PDF = '5762148a869db503eaa50c835eb23e7e81f0a06df544737c6af8f91b36cf8fc5'
PLAN = '9ab9da90b22ef07d57b0b95a3a8037046200642d98920f6ecf10505d26a8bb4f'
REVIEW = '10faee0033d2bc307ea3682ed56c812c24602a858ce3f8bc2f947846e19c2aa8'
CONTRAST = '10ecd30584537ac93df21b77807d0b7fe2920e860eea60b2b019d5854ec21d0b'
PANELS = (
    ('V',19,(0,0,633,402),'291cc87e01c40a8ad4a9c2dcbdb827e867caa27ab6cb00e24b7d4abca2f1130f'),
    ('W',21,(0,0,315,215),'919c541a87254e66787d2935fe6dd1f6b1e4e981c78bba63a5b586f1a70ee26f'),
)
LABEL = 'Acanthurus mata'


def read_pin(path,sha):
    raw=path.read_bytes()
    if digest(raw)!=sha:
        raise ValueError('Private source or plan pin mismatch')
    return raw


def union(a,b):
    return min(a[0],b[0]),min(a[1],b[1]),max(a[2],b[2]),max(a[3],b[3])


def overlaps(a,b):
    return not (a[2]<b[0] or b[2]<a[0] or a[3]<b[1] or b[3]<a[1])


def image_features(im,cv2,detector):
    return guard.fingerprints(im),guard.geometry_features(im,cv2,detector)


def candidates(a,b,cv2,matcher):
    ah,ag=a;bh,bg=b
    pairs=((ag[0],bg[0]),(ag[0],bg[1]),(ag[1],bg[0]))
    return (guard.hash_candidate(ah,bh),
            any(guard.g.match_features(x,y,cv2,matcher) is not None for x,y in pairs),
            all(x.descriptors is None or y.descriptors is None for x,y in pairs))


def compare_variant_set(qs, refs, cv2, matcher):
    values=[[candidates(q,ref,cv2,matcher) for q in qs] for ref in refs]
    return dict(reference_assets=len(refs),
                hash_candidate_assets=sum(any(a for a,_,_ in pairs) for pairs in values),
                geometry_candidate_assets=sum(any(b for _,b,_ in pairs) for pairs in values),
                featureless_variant_pairs=sum(c for pairs in values for _,_,c in pairs))


def source_credit(credit):
    return ''.join(c for c in unicodedata.normalize('NFKD',credit.casefold()) if not unicodedata.combining(c))


def run(source,bank,noaa,pr,runtime):
    import fitz
    read_pin(source/'plan.txt',PLAN);read_pin(source/'contrast-plan.txt',CONTRAST)
    readings=json.loads(read_pin(source/'review.json',REVIEW))['readers']
    if len(readings)!=2 or {x['id'] for x in readings}!={'A','B'}:
        raise ValueError('Two independently pinned readers required')
    cv2=guard.g._opencv()
    old_threads=cv2.getNumThreads();cv2.setNumThreads(1)
    try:
        detector=cv2.SIFT_create(nfeatures=guard.g.KEYPOINT_LIMIT);matcher=cv2.BFMatcher(cv2.NORM_L2)
        with ExitStack() as stack:
            doc=stack.enter_context(fitz.open(stream=read_pin(source/'Robertson2021.pdf',PDF),filetype='pdf'))
            if doc.page_count!=6 or 'CC BY 4.0' not in doc[0].get_text():
                raise ValueError('Unexpected article or rights text')
            page=doc[2]
            if 'Two of those' not in page.get_text() or 'different individual' not in page.get_text():
                raise ValueError('Photographic event changed')
            variants=[];crops=[];panel_info=[]
            for token,x,rect,sha in PANELS:
                pix=fitz.Pixmap(doc,x)
                full=Image.open(io.BytesIO(fitz.Pixmap(fitz.csRGB,pix).tobytes('png')))
                panel=full.crop(rect)
                raw=v._png(panel)
                if digest(raw)!=sha or read_pin(source/'blind'/(token+'.png'),sha)!=raw:
                    raise ValueError('Panel crop changed')
                rr=[y[token] for y in readings]
                if any(z['focal']!='single_complete' or tuple(z['dimensions'])!=panel.size for z in rr):
                    raise ValueError('Panel readability not agreed')
                box=union(*[z['bbox'] for z in rr])
                marker=union(*[z['marker'] for z in rr])
                if overlaps(box,marker) or iou(*[z['bbox'] for z in rr])<.7:
                    raise ValueError('Marker or reader disagreement')
                crop=panel.crop(box)
                if crop.width<160 or crop.height<90:
                    raise ValueError('Focal below pixel floor')
                crops.append(crop)
                variants.append([image_features(im,cv2,detector) for im in (panel,crop)])
                panel_info.append(dict(panel=token,panel_sha256=sha,dimensions=list(panel.size),
                                       focal_dimensions=list(crop.size),focal_iou=round(iou(*[z['bbox'] for z in rr]),6),
                                       panel_marker_outside_union=True))
            z={}
            for name,sha in list(ARCHIVES.items())[:3]:
                path=bank/name
                if digest(path.read_bytes())!=sha: raise ValueError('Bank archive mismatch')
                z[name]=stack.enter_context(ZipFile(path))
            meta=z['Finder-Acanthurus-bank16-snapshot-metadata.zip']
            reg=manifest_rows(meta,'registry16.json',REG);rows=reg['rows']
            held=rights.linked_digital_tokens(rows,rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,rows))
            loc={i['file']:i for i in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
            eligible={row['record_id']:row for row in rows if row['record_id'] not in held and
                      row['modality'] in s.MODALITIES and row['taxon']['name'] in s.LABELS and
                      reg['audit'][row['record_id']]['state'] in s.STATES}
            boxes=s.boxes_manifest(pin(meta,'boxes-rights-hold-registry16.json',BOX),REG,eligible)
            rights.require_all_linked_gallery_held(rows,held,set(boxes))
            gallery=[eligible[k] for k in sorted(boxes)]
            if len(rows)!=85 or len(gallery)!=14 or len(held)!=1 or LABEL in {y['taxon']['name'] for y in gallery}:
                raise ValueError('Gallery changed')
            refs=[];gal_images={};skips=0
            for row in rows:
                if row['record_id'] in held or row['rights_state']!='verified_declared':continue
                item=loc[row['file']]
                raw=pin(z[item['archive']],item['entry'],row['sha256'])
                if len(raw)!=row['bytes']:raise ValueError('Prior asset size mismatch')
                try: im=v._image(raw)
                except h.NasoFieldError:
                    skips+=1;continue
                refs.append(image_features(im,cv2,detector))
                if row['record_id'] in boxes:
                    gal_images[row['record_id']]=s.crop_image(im,boxes[row['record_id']])
            contexts=[image_features(load(pr/name,sha),cv2,detector) for name,sha in PR_RGB]
            contexts += [image_features(load(noaa/name,sha),cv2,detector) for name,sha,*_ in DISPLAY]
            pair=compare_variant_set(variants[0],variants[1],cv2,matcher)
            for info,vs in zip(panel_info,variants):
                info['bank']=compare_variant_set(vs,refs,cv2,matcher)
                info['prior_noaa']=compare_variant_set(vs,contexts,cv2,matcher)
                info['exact_bank_bytes']=sum(y['sha256']==info['panel_sha256'] for y in rows)
            checked=[pair]+[i[k] for i in panel_info for k in ('bank','prior_noaa')]
            blocked=any(x['hash_candidate_assets'] or x['geometry_candidate_assets'] for x in checked) or any(x['exact_bank_bytes'] for x in panel_info)
            usable=[y for y in gallery if y['photo_credit'] is not None and 'estape' not in source_credit(y['photo_credit'])]
            scores=[]
            if not blocked:
                with patch.object(socket.socket,'connect',d._network_blocked),patch.object(socket,'create_connection',d._network_blocked):
                    import torch
                    d.configure_cpu_threads(torch)
                    model=h.load_backbone_bytes((runtime/'model.safetensors').read_bytes(),(runtime/'config.json').read_bytes())
                    def feat(im):
                        return dict(dino=d._dino_descriptor(model,im),combined=d.descriptors(im)['combined'],
                                    chroma=palette.histograms(im)['rgb_chromaticity'])
                    gfeatures=[feat(gal_images[y['record_id']]) for y in usable]
                    for crop in crops:
                        q=feat(crop);names={}
                        for method in ('dino','combined','chroma'):
                            def affinity(x):return palette.affinity(q[method],x[method]) if method=='chroma' else float(np.dot(q[method],x[method]))
                            j=min(range(len(usable)),key=lambda j:(-affinity(gfeatures[j]),usable[j]['sha256']))
                            names[method]=usable[j]['taxon']['name']
                        scores.append(dict(nominal_top_labels=names,all_methods_agree=len(set(names.values()))==1,
                                           status='abstain',confidence=None))
            return dict(schema='finder-mata-documentary-controls-v1',pdf_sha256=PDF,plan_sha256=PLAN,review_sha256=REVIEW,
                        contrast_plan_sha256=CONTRAST,bank_decodable_assets=len(refs),unsupported_nonheld_assets=skips,
                        held_assets_not_decoded=len(held),panel_results=panel_info,mutual_variant_copy_screen=pair,
                        gallery_rows=len(gallery),gallery_rows_after_declared_credit_filter=len(usable),
                        source_nominal_label=LABEL,source_groups=1,prior_label_present=False,copy_screen_blocked=blocked,
                        nominal_contrasts=scores,original_camera_bytes=False,model_eligible=False,training_performed=False,
                        independence_certified=False,scientific_validation=False,accepted_species_identifications=0)
    finally:cv2.setNumThreads(old_threads)


if __name__=='__main__':
    if len(sys.argv)!=6:raise SystemExit('Usage: script source bank noaa-flickr noaa-pr-blind runtime')
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
