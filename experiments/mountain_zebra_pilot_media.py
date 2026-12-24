"""Bounded acquisition and privacy-preserving preflight of the locked pilot."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
from io import BytesIO
import json
from pathlib import Path
import threading
import urllib.parse
import urllib.request

from PIL import Image,ImageDraw
from finder_audit.near_duplicates import difference_hash
from finder_audit.provenance import stable_digest
from mountain_zebra_pilot_selection import BASE

SELECTION="bc47fcc2d79b3e207d01842911add42e4fce21d409fc3dd7da384b468bb51030"
MAX_FILE=8*1024**2
MAX_TOTAL=768*1024**2
ROLES={"shared","far_only","near_only","test"}


def locked(directory):
    selected=json.loads((directory/"selection.json").read_text())
    if stable_digest(selected)!=SELECTION:
        raise ValueError("Selection fingerprint differs")
    if len(selected)!=263 or sum(len(e["frames"]) for e in selected)!=263:
        raise ValueError("Locked selection count differs")
    return selected


def path(directory,i,j):
    return directory/"local"/f"event-{i+1:03d}-frame-{j+1}.jpg"


def acquire(directory):
    selected=locked(directory)
    (directory/"local").mkdir(exist_ok=False)
    budget=0
    mutex=threading.Lock()
    def download(item):
        nonlocal budget
        i,j,f=item
        url=BASE+urllib.parse.quote(f["file_name"],safe="/")
        with urllib.request.urlopen(url,timeout=45) as response:
            if response.geturl()!=url:
                raise ValueError("Unexpected redirect")
            raw=response.read(MAX_FILE+1)
        if not raw or len(raw)>MAX_FILE:
            raise ValueError("Image size budget")
        with mutex:
            budget+=len(raw)
            if budget>MAX_TOTAL:
                raise ValueError("Total image budget")
        path(directory,i,j).write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()
    items=[(i,j,f) for i,e in enumerate(selected) for j,f in enumerate(e["frames"])]
    hashes=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for digest in pool.map(download,items):
            hashes.append(digest)
            if len(hashes)%30==0:
                print("Fetched",len(hashes),flush=True)
    (directory/"byte-hashes.json").write_text(json.dumps(hashes,indent=2)+"\n",encoding="utf-8")
    print("Total image bytes",budget)


def crossing_roles(a,b):
    if a not in ROLES or b not in ROLES:
        raise ValueError("Unknown pilot role")
    if (a=="test") == (b=="test"):
        return ()
    tr = b if a=="test" else a
    return tuple(arm for arm,role in (("far","far_only"),("near","near_only")) if tr in ("shared",role))


def preflight(directory):
    selected=locked(directory)
    hashes=json.loads((directory/"byte-hashes.json").read_text())
    if len(hashes)!=263:
        raise ValueError("Missing ordered byte hashes")
    seen=defaultdict(set);records=[];thumbs=[];size=0
    for i,e in enumerate(selected):
        for j,f in enumerate(e["frames"]):
            raw=path(directory,i,j).read_bytes();size+=len(raw)
            if hashlib.sha256(raw).hexdigest()!=hashes[len(records)] or len(raw)>MAX_FILE or size>MAX_TOTAL:
                raise ValueError("Local bytes changed or budget exceeded")
            with Image.open(BytesIO(raw)) as source:
                if (source.format!="JPEG" or getattr(source,"n_frames",1)!=1 or source.size!=(f["width"],f["height"])
                        or source.width*source.height>40_000_000 or source.getexif().get(274,1)!=1):
                    raise ValueError(f"Unexpected format/geometry at event {i+1}, frame {j+1}: {source.format}, {source.size}")
                rgb=source.convert("RGB")
                fingerprint=hashlib.sha256(str(rgb.size).encode()+rgb.tobytes()).hexdigest()
                seen[fingerprint].add(i)
                records.append((i,j,e["role"],difference_hash(rgb),fingerprint))
                rgb.thumbnail((220,145))
                thumbs.append(rgb.copy())
    crossing=sum(len(v)>1 for v in seen.values())
    comparisons=0;matches=[];arms=Counter()
    for a in range(len(records)):
        for b in range(a+1,len(records)):
            x,y=records[a],records[b]
            if x[0]==y[0]:
                continue
            comparisons+=1
            distance=(x[3]^y[3]).bit_count()
            if distance<=6:
                membership=crossing_roles(x[2],y[2])
                matches.append((distance,a,b,membership))
                arms.update(membership)
    matches.sort()
    review=[r for r in matches if r[3]]
    # Private sheets, not published. Include every event and every
    # cross-train/test hash candidate for both arms.
    sheets=directory/"private-review";sheets.mkdir(exist_ok=False)
    for start in range(0,len(thumbs),24):
        page=Image.new("RGB",(900,6*170),"white");draw=ImageDraw.Draw(page)
        for k,i in enumerate(range(start,min(start+24,len(thumbs)))):
            x,y=(k%4)*225,(k//4)*170
            draw.text((x+4,y+2),f"Event {records[i][0]+1}",fill="black")
            im=thumbs[i];page.paste(im,(x+(225-im.width)//2,y+18))
        page.save(sheets/f"events-{start//24+1:02d}.jpg",quality=90)
    for start in range(0,len(review),8):
        page=Image.new("RGB",(450,8*170),"white");draw=ImageDraw.Draw(page)
        for k,r in enumerate(review[start:start+8]):
            distance,a,b,_=r;y=k*170
            draw.text((4,y+2),f"Pair {start+k+1} distance {distance}",fill="black")
            page.paste(thumbs[a],(0,y+18));page.paste(thumbs[b],(225,y+18))
        page.save(sheets/f"pairs-{start//8+1:03d}.jpg",quality=90)
    (directory/"private-pairs.json").write_text(json.dumps(review,indent=2)+"\n",encoding="utf-8")
    aggregate={"selection_sha256":SELECTION,"events":len(selected),"frames":len(records),"total_bytes":size,
       "unique_decoded_pixels":len(seen),"cross_event_exact_duplicate_groups":crossing,
       "cross_event_comparisons":comparisons,"cross_event_dhash_candidates":len(matches),
       "cross_train_test_candidates_union":len(review),"cross_train_test_far":arms["far"],
       "cross_train_test_near":arms["near"],"candidate_digest":stable_digest(review),
       "ordered_byte_hash_digest":stable_digest(hashes),
       "ordered_pixel_hash_digest":stable_digest([r[4] for r in records]),
       "status":"stop_exact_cross_event_duplicate" if crossing else "private_visual_review_required"}
    (directory/"preflight.json").write_text(json.dumps(aggregate,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(aggregate,indent=2))
    if crossing:
        raise ValueError("Cross-event exact decoded-pixel duplicate groups; stop before training")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("acquire","preflight"))
    p.add_argument("--directory",required=True,type=Path)
    a=p.parse_args()
    {"acquire":acquire,"preflight":preflight}[a.stage](a.directory)
