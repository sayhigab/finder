"""A public article's non-target congener, not a species acceptance test."""
from contextlib import ExitStack
from fractions import Fraction
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
from unittest.mock import patch
from zipfile import ZipFile

from finder_audit import fish_dev_retrieval as d, naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_retrieval as s, source_photo_rights_hold as rights
from finder_audit import source_photo_query as q, source_photo_query_copy_guard as guard
from finder_audit import video_frame_preflight as video, geometric_duplicates as geometry
from experiments.acanthurus_historical_satellite_compare import ARCHIVES, REG, BOX, HOLD, MANIFEST, digest, pin, manifest_rows

PLAN = 'ea7deffa8735a1e8e13d0abacc6de4995ef858d94be24079397ca5aa6bec32cb'
MOVIE = '5cf9eae66b7efc4d77fb00324f4829de4385c2dadb9a19771d53705301d8106e'
FRAME = 'e56d0c70c093374a7ec31c935680e0d687d775eb98b559a31d0a9a6eb218777f'
SOURCE = '10.1371/journal.pone.0109007'
BOX17 = (168,258,504,494)


def get_frame(path):
    with path.open('rb') as src: raw=src.read(video.MAX_BYTES+1)
    if len(raw)!=9738594 or digest(raw)!=MOVIE:
        raise ValueError('Wrong public supplementary asset')
    with tempfile.TemporaryFile(mode='w+b') as f:
        f.write(raw);f.flush();f.seek(0)
        args=['ffmpeg','-v','error','-xerror','-protocol_whitelist','fd,pipe','-i','fd:',
              '-map','0:v:0','-an','-vf','select=eq(n\\,510)','-frames:v','1',
              '-c:v','png','-f','image2pipe','pipe:1']
        frame=subprocess.run(args,stdin=f,capture_output=True,check=True,timeout=90).stdout
    if digest(frame)!=FRAME: raise ValueError('Frozen frame extraction mismatch')
    im=v._image(frame)
    if im.size!=(640,480): raise ValueError('Unexpected frame size')
    return im


def source_gallery(folder):
    with ExitStack() as stack:
        zs={}
        for name,sha in list(ARCHIVES.items())[:3]:
            p=folder/name
            if digest(p.read_bytes())!=sha: raise ValueError('Archive pin mismatch')
            zs[name]=stack.enter_context(ZipFile(p))
        meta=zs['Finder-Acanthurus-bank16-snapshot-metadata.zip']
        obj=manifest_rows(meta,'registry16.json',REG);all_rows=obj['rows']
        # Check known exact bytes, DOI and author provenance only, not independent capture.
        if any(row['sha256'] in (FRAME,MOVIE) or '0109007' in json.dumps(row)
               or 'peyton' in json.dumps(row).casefold() for row in all_rows):
            raise ValueError('Possible source provenance overlap')
        held=rights.read_holds(pin(meta,'rights-hold-registry16.json',HOLD),REG,all_rows)
        closure=rights.linked_digital_tokens(all_rows,held)
        eligible={x['record_id']:x for x in all_rows if x['record_id'] not in closure
                  and x['modality'] in s.MODALITIES and x['taxon']['rank']=='species'
                  and x['taxon']['name'] in s.LABELS and obj['audit'][x['record_id']]['state'] in s.STATES}
        boxes=s.boxes_manifest(pin(meta,'boxes-rights-hold-registry16.json',BOX),REG,eligible)
        rights.require_all_linked_gallery_held(all_rows,held,set(boxes))
        rows=[eligible[k] for k in sorted(boxes)]
        if len(all_rows)!=85 or len(rows)!=14 or len(closure)!=1:raise ValueError('Frozen gallery changed')
        loc={x['file']:x for x in json.loads(pin(meta,'restore-snapshot.json',MANIFEST))['originals']}
        whole=[];crops=[]
        for row in rows:
            item=loc[row['file']];raw=pin(zs[item['archive']],item['entry'],row['sha256'])
            if item['sha256']!=row['sha256'] or len(raw)!=row['bytes'] or item['bytes']!=row['bytes']:
                raise ValueError('Original pin mismatch')
            im=v._image(raw);whole.append(im);crops.append(s.crop_image(im,boxes[row['record_id']]))
    return rows,whole,crops


def copy_screen(im, refs):
    cv2=geometry._opencv();old=cv2.getNumThreads();cv2.setNumThreads(1)
    hashed=geometric=any_candidates=featureless=0
    try:
        detector=cv2.SIFT_create(nfeatures=geometry.KEYPOINT_LIMIT);matcher=cv2.BFMatcher(cv2.NORM_L2)
        ph=guard.fingerprints(im);pg=guard.geometry_features(im,cv2,detector)
        for ref in refs:
            a=guard.hash_candidate(ph,guard.fingerprints(ref));rg=guard.geometry_features(ref,cv2,detector)
            pairs=((pg[0],rg[0]),(pg[0],rg[1]),(pg[1],rg[0]))
            b=any(geometry.match_features(x,y,cv2,matcher) is not None for x,y in pairs)
            hashed+=a;geometric+=b;any_candidates+=a or b
            featureless+=all(x.descriptors is None or y.descriptors is None for x,y in pairs)
    finally:cv2.setNumThreads(old)
    return dict(reference_assets=len(refs),hash_candidates=hashed,geometry_candidates=geometric,
                either_candidates=any_candidates,featureless_pairs=featureless)


def run(movie,folder,plan,runtime):
    if digest(plan.read_bytes())!=PLAN:raise ValueError('Frozen plan changed')
    summary=video.run(movie,MOVIE)
    if (Fraction(summary['timebase'])!=Fraction(1001,30000)
        or summary['analysis']['all_decoded']['rows']!=597
        or summary['analysis']['fixed_sparse_seconds']['rows']!=4):raise ValueError('Timeline changed')
    im=get_frame(movie);crop=q.query_crop(im,BOX17)
    rows,whole,crops=source_gallery(folder)
    strict=[i for i,row in enumerate(rows) if row['modality']=='natural_underwater']
    if len(strict)!=8:raise ValueError('Frozen natural subset changed')
    # A limited gallery-only development screen; not the complete upload gate.
    screens={'whole_to_whole':copy_screen(im,whole),'crop_to_crop':copy_screen(crop,crops),
             'crop_to_whole':copy_screen(crop,whole)}
    result=dict(schema='finder-hawaii-video-development-v1',plan_sha256=PLAN,source_movie_sha256=MOVIE,
                selected_frame_sha256=FRAME,source_groups=1,source_groups_independent_certified=False,
                nominal_external_congener='Acanthurus nigrofuscus',registry_sha256=REG,boxes_sha256=BOX,
                holds_sha256=HOLD,known_source_metadata_matches=0,copy_screen_gallery_only=screens,
                frame_size=list(im.size),focal_crop_size=list(crop.size),source_modality='in_situ_experimental_context',
                status='abstain',identified_taxon=None,confidence=None,model_eligible=False,
                scientific_validation=False,training_performed=False,cohorts={})
    if any(r['either_candidates'] for r in screens.values()):
        result['reason']='gallery_copy_candidate_review_required';return result
    with patch.object(socket.socket,'connect',d._network_blocked),patch.object(socket.socket,'connect_ex',d._network_blocked),patch.object(socket,'create_connection',d._network_blocked):
        import torch, transformers, safetensors
        if (torch.__version__,transformers.__version__,safetensors.__version__)!=('2.6.0+cpu','4.48.3','0.5.3'):
            raise ValueError('Frozen encoder runtime differs')
        d.configure_cpu_threads(torch)
        config=(runtime/'config.json').read_bytes()
        if digest(config)!=q.CONFIG_SHA256:raise ValueError('Config pin mismatch')
        model=h.load_backbone_bytes((runtime/'model.safetensors').read_bytes(),config)
        views={'whole':d._dino_descriptor(model,im),'crop':d._dino_descriptor(model,crop)}
        features=[{'whole':d._dino_descriptor(model,a),'crop':d._dino_descriptor(model,b)} for a,b in zip(whole,crops)]
    for name,subset in (('mixed',range(len(rows))),('strict_natural',strict)):
        rr=[rows[i] for i in subset];ff=[features[i] for i in subset]
        methods={'whole_only':q.rank_nominal({'whole':views['whole']},rr,ff,4),
                 'crop_only':q.rank_nominal({'whole':views['crop']},rr,[{'whole':x['crop']} for x in ff],4),
                 'equal_fusion':q.rank_nominal(views,rr,ff,4)}
        result['cohorts'][name]={'assets':len(rr),'nominal_lists':{k:[x['taxon_name'] for x in vv] for k,vv in methods.items()}}
    result['reason']='out_of_gallery_congener_no_validated_rejection';result['backbone_sha256']=h.BACKBONE_SHA256
    return result


if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('movie bank16 plan runtime')
    print(json.dumps(run(*(Path(x) for x in sys.argv[1:])),sort_keys=True,indent=2,allow_nan=False))
