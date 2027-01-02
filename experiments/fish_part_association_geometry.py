"""Audit ambiguous fish/body-part association from published bounding boxes.

No identity links are provided by the source: geometry is not ground truth.
"""
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import sys
from zipfile import ZipFile

from PIL import Image

ARCHIVE = '5ffc2b0007dc29002355a44174e36b1e8771d5b254e717aa2363098c9d379b89'
PLAN = '05118aa68c7851450ce7886f9d636dfccf288319d10cca74a5381d0c22ecc04b'
PREFIX = 'pz9jpjtf7f-1/'
EPS = 2e-6


def digest(data):
    return hashlib.sha256(data).hexdigest()


def area(b):
    return (b[2]-b[0])*(b[3]-b[1])


def intersection(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))


def center(b):
    return ((b[0]+b[2])/2,(b[1]+b[3])/2)


def center_in(part,body):
    x,y = center(part)
    return body[0] <= x <= body[2] and body[1] <= y <= body[3]


def contained(part,body):
    return intersection(part,body)/area(part) >= .8


def parse_labels(raw):
    out = [[],[],[]]
    clipped = 0
    for line in raw.decode('ascii').splitlines():
        if not line.strip(): continue
        fields = line.split()
        if len(fields)!=5 or fields[0] not in ('0','1','2'):
            raise ValueError('Malformed label')
        x,y,w,h = map(float,fields[1:])
        if not all(math.isfinite(v) for v in (x,y,w,h)) or w<=0 or h<=0:
            raise ValueError('Nonfinite or degenerate box')
        b=(x-w/2,y-h/2,x+w/2,y+h/2)
        if min(b)<-EPS or max(b)>1+EPS:
            raise ValueError('Annotation outside rounding tolerance')
        clipped += any(v<0 or v>1 for v in b)
        b=tuple(max(0,min(1,v)) for v in b)
        if area(b)<=0: raise ValueError('Degenerate clipped box')
        out[int(fields[0])].append(b)
    return out,clipped


def evaluate(heads,tails,bodies,size):
    """Count certificates, never presume an annotation's true owner."""
    w,h=size
    stats=Counter({k:0 for k in ('bodies','A_unique','B_unique','C_conservative','A_B_different_pair','A_only','B_only','B_shared_part','B_intersecting_parts','B_close_centers','A_missing_head','A_multiple_heads','A_missing_tail','A_multiple_tails','B_missing_head','B_multiple_heads','B_missing_tail','B_multiple_tails')})
    stats['bodies']=len(bodies)
    def candidates(b,rule,parts): return [i for i,p in enumerate(parts) if rule(p,b)]
    def pair(b,rule,prefix):
        hs,ts=candidates(b,rule,heads),candidates(b,rule,tails)
        for name,indices in [('head',hs),('tail',ts)]:
            if not indices: stats[prefix+'_missing_'+name]+=1
            elif len(indices)>1: stats[prefix+'_multiple_'+name+'s']+=1
        return (hs[0],ts[0]) if len(hs)==len(ts)==1 else None
    for b in bodies:
        a,p=pair(b,center_in,'A'),pair(b,contained,'B')
        stats['A_unique']+=a is not None
        stats['B_unique']+=p is not None
        stats['A_only']+=a is not None and p is None
        stats['B_only']+=p is not None and a is None
        stats['A_B_different_pair']+=a is not None and p is not None and a!=p
        if p is None: continue
        head,tail=heads[p[0]],tails[p[1]]
        shared=any(sum(contained(part,body) for body in bodies)!=1 for part in (head,tail))
        crosses=intersection(head,tail)>0
        x1,y1=center(head);x2,y2=center(tail)
        dist=math.hypot((x1-x2)*w,(y1-y2)*h)
        diag=math.hypot((b[2]-b[0])*w,(b[3]-b[1])*h)
        close=dist<.35*diag
        stats['B_shared_part']+=shared
        stats['B_intersecting_parts']+=crosses
        stats['B_close_centers']+=close
        stats['C_conservative']+=not(shared or crosses or close)
    return stats


def run(archive,plan):
    if digest(plan.read_bytes())!=PLAN or digest(archive.read_bytes())!=ARCHIVE:
        raise ValueError('Source or plan pin changed')
    totals=Counter(); dates=Counter(); hashes=Counter(); dimensions=Counter()
    invalid=0; clips=0; annotations=0; by_class=Counter(); cohorts={k:Counter() for k in ('zero_annotated_bodies','one_annotated_body','multiple_annotated_bodies')}
    with ZipFile(archive) as z:
        names=z.namelist()
        if len(names)!=1201 or len(set(names))!=1201 or any(not n.startswith(PREFIX) or len(PurePosixPath(n).parts)!=2 for n in names):
            raise ValueError('Archive inventory changed')
        classes=z.read(PREFIX+'classes.txt').decode('ascii').splitlines()
        if classes!=['kepala','ekor','ikan']: raise ValueError('Class order changed')
        jpgs=sorted(n for n in names if n.endswith('.jpg'))
        expected={n[:-4]+'.txt' for n in jpgs}|{PREFIX+'classes.txt'}|set(jpgs)
        if set(names)!=expected or len(jpgs)!=600: raise ValueError('Pair inventory changed')
        for n in jpgs:
            dat=z.read(n);hashes[digest(dat)]+=1
            with Image.open(io.BytesIO(dat)) as im:
                if im.format!='JPEG' or not 0<im.width*im.height<=20_000_000: raise ValueError('Unexpected image')
                size=im.size
                # The annotations refer to stored image coordinates, before EXIF transpose.
                im.verify()
            dimensions[size]+=1
            m=re.fullmatch(r'IMG_(\d{8})_\d{6}\.jpg',PurePosixPath(n).name)
            dates[m.group(1) if m else 'unparsed']+=1
            try:
                labels,clipped=parse_labels(z.read(n[:-4]+'.txt'))
            except ValueError:
                invalid+=1
                continue
            clips+=clipped
            for k,a in zip(('head','tail','body'),labels): by_class[k]+=len(a)
            annotations+=sum(len(x) for x in labels)
            count=len(labels[2]);key='zero_annotated_bodies' if count==0 else 'one_annotated_body' if count==1 else 'multiple_annotated_bodies'
            cohorts[key]['scenes']+=1
            result=evaluate(*labels,size)
            totals.update(result);cohorts[key].update(result)
            cohorts[key]['heads']+=len(labels[0]);cohorts[key]['tails']+=len(labels[1])
    return dict(schema='finder-fish-part-association-geometry-v1',source_doi='10.17632/pz9jpjtf7f.1',archive_sha256=ARCHIVE,plan_sha256=PLAN,
                images=len(jpgs),exact_duplicate_images=sum(n-1 for n in hashes.values()),unique_image_sizes=len(dimensions),
                filename_date_proxies=len(dates)-('unparsed' in dates),unparsed_filename_dates=dates['unparsed'],invalid_label_scenes=invalid,
                annotation_boxes_valid_scenes=annotations,clipped_rounding_boxes=clips,counts=dict(by_class),aggregate=dict(totals),
                cohorts={k:dict(v) for k,v in cohorts.items()},identity_links_available=False,species_accuracy=False,training_performed=False,model_eligible=False)


if __name__=='__main__':
    if len(sys.argv)!=3: raise SystemExit('Usage: script archive plan')
    print(json.dumps(run(Path(sys.argv[1]),Path(sys.argv[2])),sort_keys=True,indent=2,allow_nan=False))
