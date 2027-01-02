"""Private pixel review preparations and aggregate of declared visibility only."""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw
from finder_audit import naso_field_head as h, naso_field_views as v
from finder_audit import source_photo_registry as r, source_photo_retrieval as s
from finder_audit import source_photo_components as c

REGISTRY='registry16.json'
BOXES='boxes-rights-hold-registry16.json'
HOLDS='rights-hold-registry16.json'
REG_PIN='4723aacd06f41a7e114c11eeb9b1345fcff7f98c5affa6513225ab50f8bc50a6'
BOX_PIN='2705d15eedf2fc406aa9756a7f2e7f854f28eadd2ef69efde0b8410297c3201d'
HOLD_PIN='31e0694827aee476a65885edd5376d8c071cce1deb81fd89ff9fa1c6357b0839'
CONDITIONS=('224','448','native')
HEX64=re.compile(r'[0-9a-f]{64}\Z')
MAX_REVIEW_JSON=64*1024
PEDUNCLE=('visible','indeterminate','not_visible')
SPINE=('resolved','indeterminate','not_visible')


def letterbox(im, size):
    if size not in (224,448): raise ValueError('Unsupported view')
    w, ht=im.size
    scale=size/max(w, ht)
    nw,nh=(max(1,min(size,round(d*scale))) for d in (w,ht))
    canvas=Image.new('RGB',(size,size),h.FILL)
    canvas.paste(im.resize((nw,nh),Image.Resampling.BICUBIC),((size-nw)//2,(size-nh)//2))
    return canvas


def png(im):
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()


def tag(condition, sha):
    return hashlib.sha256(('finder-peduncle-view-v1:'+condition+':'+sha).encode()).hexdigest()[:12]


def prepare(root, out):
    with v._root_fd(root) as src, v._root_fd(out) as dst:
        import os
        if os.listdir(dst): raise ValueError('Empty private output required')
        obj,rows,boxes,_=s.reviewed_gallery(src,REGISTRY,REG_PIN,BOXES,BOX_PIN,[REGISTRY,BOXES,HOLDS],HOLDS,HOLD_PIN,require_context_holds=True)
        if len(rows)!=14: raise ValueError('Frozen gallery size differs')
        component=c.components(obj['rows'],c.CURRENT_POLICY)
        focal={};lookup=[]
        for row in rows:
            raw=v._private_read(src,row['file'],h.MAX_IMAGE_BYTES,'development image')
            if h._digest(raw)!=row['sha256'] or len(raw)!=row['bytes']: raise ValueError('Original bytes differ')
            image=s.crop_image(v._image(raw),boxes[row['record_id']]); focal[row['sha256']]=image
            lookup.append({'sha256':row['sha256'],'component':component[row['record_id']],
                           'modality':row['modality'],'size':list(image.size),
                           'tags':{condition:tag(condition,row['sha256']) for condition in CONDITIONS}})
        for condition in CONDITIONS:
            order=sorted(lookup,key=lambda x:x['tags'][condition])
            if len({x['tags'][condition] for x in order})!=14: raise ValueError('Opaque tag collision')
            if condition=='native':
                for row in order:
                    image=focal[row['sha256']]
                    r.output_file(dst,row['tags'][condition]+'.png',png(image))
            else:
                size=int(condition); cols=4 if size==224 else 2; per_sheet=cols*2
                for start in range(0,len(order),per_sheet):
                    chunk=order[start:start+per_sheet]
                    canvas=Image.new('RGB',(cols*size,2*(size+22)),(240,240,240));draw=ImageDraw.Draw(canvas)
                    for i,row in enumerate(chunk):
                        xx=(i%cols)*size;yy=(i//cols)*(size+22)
                        canvas.paste(letterbox(focal[row['sha256']],size),(xx,yy+22))
                        draw.text((xx+5,yy+5),row['tags'][condition],fill=(0,0,0))
                    r.output_file(dst,f'view{condition}-{start//per_sheet+1}.png',png(canvas))
        # Only this manifest joins condition tags and source. Never share it
        # with a reviewer before declarations, or publish it.
        payload=json.dumps({'schema':'finder-peduncle-private-index-v1','rows':lookup},sort_keys=True,indent=2).encode()
        r.output_file(dst,'private-index.json',payload)
        return {'gallery_assets':len(lookup),'conditions':list(CONDITIONS),'index_sha256':h._digest(payload),'native_images':14,'sheets_224':2,'sheets_448':4}


def aggregate(index, observations):
    if (not isinstance(index,dict) or set(index)!= {'schema','rows'}
            or index['schema']!='finder-peduncle-private-index-v1'
            or not isinstance(index['rows'],list) or len(index['rows'])!=14):
        raise ValueError('Invalid frozen index')
    seen=set()
    for row in index['rows']:
        if (not isinstance(row,dict) or set(row)!={'sha256','component','modality','size','tags'}
                or not isinstance(row['sha256'],str) or not HEX64.fullmatch(row['sha256'])
                or row['sha256'] in seen or type(row['component']) is not int
                or row['component']<0 or row['modality'] not in s.MODALITIES
                or not isinstance(row['size'],list) or len(row['size'])!=2
                or any(type(x) is not int or not 1<=x<=100_000 for x in row['size'])
                or row['size'][0]<160 or row['size'][1]<90
                or row['tags']!={condition:tag(condition,row['sha256']) for condition in CONDITIONS}):
            raise ValueError('Invalid or duplicate source binding')
        seen.add(row['sha256'])
    if not isinstance(observations,dict) or set(observations)!=set(CONDITIONS): raise ValueError('Missing condition')
    out={}; by_condition={}
    for condition in CONDITIONS:
        expected=[row['tags'][condition] for row in index['rows']]
        actual=observations[condition]
        if not isinstance(actual,dict) or len(expected)!=len(set(expected)) or set(actual)!=set(expected): raise ValueError('Each original exactly once per condition required')
        cp=Counter();cs=Counter();joint=Counter();components=set();strata={}
        by_condition[condition]={}
        for row in index['rows']:
            data=actual[row['tags'][condition]]
            if (not isinstance(data,list) or len(data)!=2 or data[0] not in PEDUNCLE or data[1] not in SPINE
                    or (data[1]=='resolved' and data[0]!='visible')): raise ValueError('Invalid visibility pair')
            p,sp=data;cp[p]+=1;cs[sp]+=1;joint[(p,sp)]+=1
            by_condition[condition][row['sha256']]=sp
            if sp=='resolved': components.add(row['component'])
            st=strata.setdefault(row['modality'],Counter());st['assets']+=1;st['peduncle_visible']+=p=='visible';st['spine_resolved']+=sp=='resolved'
        out[condition]={'peduncle':dict.fromkeys(PEDUNCLE,0)|dict(cp),'spine':dict.fromkeys(SPINE,0)|dict(cs),
                        'peduncle_visible_but_spine_not_resolved':sum(joint[('visible',sp)] for sp in SPINE if sp!='resolved'),
                        'represented_declared_components_resolved':len(components),
                        'by_modality':{k:dict(v) for k,v in sorted(strata.items())}}
    transitions={}
    for a,b in (('224','448'),('448','native'),('224','native')):
        counts=Counter((by_condition[a][row['sha256']],by_condition[b][row['sha256']]) for row in index['rows'])
        transitions[a+'_'+b]={x+'->'+y:counts[(x,y)] for x in SPINE for y in SPINE}
    return {'schema':'finder-peduncle-declared-visibility-v1','assets':14,'single_sequential_reader':True,
            'previously_viewed_development':True,'conditions':out,'paired_spine_transitions':transitions,
            'scientific_validation':False,'independence_certified':False,'model_eligible':False,'taxon_identified':False,
            'registry_sha256':REG_PIN,'boxes_sha256':BOX_PIN,'holds_sha256':HOLD_PIN,
            'declared_components_total':len({row['component'] for row in index['rows']}),
            'not_anatomical_absence':True}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='op',required=True)
    a=sub.add_parser('prepare');a.add_argument('bank',type=Path);a.add_argument('output',type=Path)
    a=sub.add_parser('aggregate');a.add_argument('private_root',type=Path)
    for name in ('index','index-sha256','declarations','declarations-sha256'):
        a.add_argument('--'+name,required=True)
    args=p.parse_args()
    try:
        if args.op=='prepare': ans=prepare(args.bank,args.output)
        else:
            if args.index==args.declarations: raise ValueError('Distinct input files required')
            with v._root_fd(args.private_root) as fd:
                index=v._private_read(fd,args.index,MAX_REVIEW_JSON,'private review index')
                decl=v._private_read(fd,args.declarations,MAX_REVIEW_JSON,'private declarations')
                v._pin(index,args.index_sha256,'private index');v._pin(decl,args.declarations_sha256,'declarations')
                ans=aggregate(h._json(index,'private index'),h._json(decl,'declarations'))
                ans.update(index_sha256=args.index_sha256,declarations_sha256=args.declarations_sha256)
    except (ValueError,TypeError,KeyError,OSError,h.NasoFieldError):
        print('Peduncle review blocked: invalid private input or declared visibility.',file=sys.stderr)
        return 2
    print(json.dumps(ans,sort_keys=True,indent=2,allow_nan=False))
    return 0

if __name__=='__main__': sys.exit(main())
