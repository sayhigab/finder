"""Bounded locked acquisition, exact pixel check and private visual review."""
import argparse
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import threading
import urllib.parse
import urllib.request

from PIL import Image,ImageDraw
from finder_audit.provenance import stable_digest
from finder_audit.near_duplicates import difference_hash
from karoo_event_selection import BASE

SELECTION="50fae7a77f02f8a0480312cced25461c449cc4fe10479dc91fc41afeaa93c554"
MAX_FILE=8*1024**2
MAX_TOTAL=768*1024**2


def locked(directory):
    selected=json.loads((directory/"selection.json").read_text())
    if stable_digest(selected)!=SELECTION:raise ValueError("Selection fingerprint differs")
    return selected


def local_path(directory,event,frame):
    return directory/"local"/f"event-{event+1:03d}-frame-{frame+1}.jpg"


def acquire(directory):
    selected=locked(directory)
    local=directory/"local";local.mkdir(exist_ok=False)
    budget=0
    mutex=threading.Lock()
    def download(item):
        nonlocal budget
        i,j,f=item
        url=BASE+urllib.parse.quote(f["file_name"],safe="/")
        with urllib.request.urlopen(url,timeout=45) as response:
            if response.geturl()!=url:raise ValueError("Unexpected redirect")
            raw=response.read(MAX_FILE+1)
        if not raw or len(raw)>MAX_FILE:raise ValueError("Image size budget")
        with mutex:
            budget+=len(raw)
            if budget>MAX_TOTAL:raise ValueError("Total image budget")
        path=local_path(directory,i,j)
        path.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()
    items=[(i,j,f) for i,e in enumerate(selected) for j,f in enumerate(e["frames"])]
    hashes=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for h in pool.map(download,items):
            hashes.append(h)
            if len(hashes)%30==0:print("Fetched",len(hashes),flush=True)
    (directory/"byte-hashes.json").write_text(json.dumps(hashes,indent=2)+"\n")
    print("Total image bytes",budget)


def preflight(directory):
    selected=locked(directory)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    if len(hashes)!=240:raise ValueError("Missing byte fingerprints")
    seen=defaultdict(set);records=[];thumbs=[];size=0
    for i,e in enumerate(selected):
        for j,f in enumerate(e["frames"]):
            path=local_path(directory,i,j)
            raw=path.read_bytes();size+=len(raw)
            if hashlib.sha256(raw).hexdigest()!=hashes[len(records)]:raise ValueError("Local bytes changed")
            if len(raw)>MAX_FILE or size>MAX_TOTAL:raise ValueError("Budget")
            with Image.open(BytesIO(raw)) as source:
                if source.format!="JPEG" or getattr(source,"n_frames",1)!=1 or source.size!=(f["width"],f["height"]) or source.width*source.height>40_000_000 or source.getexif().get(274,1)!=1:
                    raise ValueError(f"Unexpected format/geometry at event {i+1}, frame {j+1}: {source.format}, {source.size}")
                rgb=source.convert("RGB")
                fingerprint=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
                seen[fingerprint].add(i)
                records.append((i,j,e["location"],e["split"],difference_hash(rgb),fingerprint))
                rgb.thumbnail((270,170))
                thumbs.append(rgb.copy())
    crossing=sum(len(v)>1 for v in seen.values())
    if crossing:raise ValueError(f"Cross-event exact duplicate pixel groups: {crossing}")
    comparisons=0;matches=[]
    for a in range(len(records)):
        for b in range(a+1,len(records)):
            x,y=records[a],records[b]
            if x[0]==y[0]:continue
            comparisons+=1
            d=(x[4]^y[4]).bit_count()
            if d<=6:matches.append((d,a,b,x[2]!=y[2],x[3]!=y[3]))
    matches.sort()
    cross=[r for r in matches if r[3]]
    review=[r for r in cross if r[0]==0][:20]+[r for r in cross if r[0]>0][:10]
    # Private sheets for every event, display source images only; not exported.
    sheets=directory/"private-review";sheets.mkdir(exist_ok=False)
    for start in range(0,len(selected),8):
        page=Image.new("RGB",(840,8*196),"white");draw=ImageDraw.Draw(page)
        for offset,i in enumerate(range(start,min(start+8,len(selected)))):
            y=offset*196
            draw.text((7,y+3),f"Event {i+1}",fill="black")
            for j in range(3):
                im=thumbs[i*3+j];page.paste(im,(j*280+(280-im.width)//2,y+20))
        page.save(sheets/f"events-{start//8+1:02d}.jpg",quality=88)
    for start in range(0,len(review),5):
        page=Image.new("RGB",(570,5*195),"white");draw=ImageDraw.Draw(page)
        for offset,r in enumerate(review[start:start+5]):
            _,a,b,*_=r;y=offset*195
            draw.text((8,y+2),f"Candidate {start+offset+1}, distance {r[0]}",fill="black")
            page.paste(thumbs[a],(5,y+20));page.paste(thumbs[b],(290,y+20))
        page.save(sheets/f"pairs-{start//5+1:02d}.jpg",quality=88)
    (directory/"private-pairs.json").write_text(json.dumps(review,indent=2)+"\n")
    aggregate={"selection_sha256":SELECTION,"frames":len(records),"events":len(selected),
       "total_bytes":size,"unique_decoded_pixels":len(seen),"cross_event_exact_duplicate_groups":crossing,
       "cross_event_comparisons":comparisons,"candidate_count":len(matches),
       "cross_location_candidates":len(cross),"cross_partition_candidates":sum(r[4] for r in matches),
       "cross_location_zero_candidates":sum(r[0]==0 for r in cross),"review_count":len(review),
       "ordered_byte_hash_digest":stable_digest(hashes),
       "ordered_pixel_hash_digest":stable_digest([r[5] for r in records])}
    (directory/"preflight.json").write_text(json.dumps(aggregate,indent=2)+"\n")
    print(json.dumps(aggregate,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("acquire","preflight"))
    p.add_argument("--directory",required=True,type=Path)
    a=p.parse_args()
    {"acquire":acquire,"preflight":preflight}[a.stage](a.directory)
