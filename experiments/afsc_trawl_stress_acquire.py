"""Fetch only the frozen AFSC pool, verify source bytes, withhold hash conflicts."""
import argparse
import base64
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import urllib.parse

from PIL import Image
from finder_audit.source_photo_query_copy_guard import fingerprints, hash_candidate
from afsc_trawl_stress_select import canon, digest, private_write, PREFIX

SELECTION = "597af4f438eadd8b41a9fc0a910a1a88dd43b405a84c36a721767eb4a257b581"
PINS = "ea7a414d99ba3868b60a17480c10f00bb26e5f3b10d5c21e35d1c2ea02a322eb"
BUCKET = "https://storage.googleapis.com/nmfs_odp_afsc/"


def inputs(root):
    a = (root/"selection.json").read_bytes()
    b = (root/"pins.json").read_bytes()
    if digest(a)!=SELECTION or digest(b)!=PINS:
        raise ValueError("Frozen manifests changed")
    rows = json.loads(a)["rows"]
    pins = json.loads(b)["rows"]
    if len(rows)!=44 or len(pins)!=44:
        raise ValueError("Wrong pool")
    for i,(row,pin) in enumerate(zip(rows,pins)):
        name = PREFIX+row["group"][-1]+"/frames/"+row["name"]
        if row["ordinal"]!=i or pin["ordinal"]!=i or pin["object"]!=name:
            raise ValueError("Manifest association changed")
    return rows,pins


def check(raw,row,pin):
    if len(raw)!=pin["bytes"] or base64.b64encode(hashlib.md5(raw).digest()).decode()!=pin["md5"]:
        raise ValueError("Source bytes mismatch")
    with Image.open(io.BytesIO(raw)) as im:
        if im.format!="PNG" or im.size!=(row["width"],row["height"]):
            raise ValueError("Image format or shape mismatch")
        im.verify()
    with Image.open(io.BytesIO(raw)) as im:
        if im.getexif().get(274,1)!=1:
            raise ValueError("Image orientation mismatch")
        im.load()
    return digest(raw)


def get_one(root,row,pin):
    path=root/f'{row["ordinal"]:03d}.png'
    if path.exists():
        if path.is_symlink() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe existing media")
        raw=path.read_bytes()
    else:
        import requests
        url=BUCKET+urllib.parse.quote(pin["object"],safe="/")
        gen=pin["generation"]
        with requests.get(url,params={"generation":gen,"ifGenerationMatch":gen},
                          stream=True,allow_redirects=False,timeout=(10,45)) as resp:
            if resp.status_code!=200 or resp.headers.get("x-goog-generation")!=gen:
                raise ValueError("Source HTTP or generation mismatch")
            raw=resp.raw.read(pin["bytes"]+1,decode_content=False)
        check(raw,row,pin)
        private_write(path,raw)
    return {"ordinal":row["ordinal"],"sha256":check(raw,row,pin),"bytes":len(raw)}


def acquire(root):
    rows,pins=inputs(root)
    with ThreadPoolExecutor(max_workers=4) as pool:
        stored=list(pool.map(lambda pair:get_one(root,*pair),zip(rows,pins)))
    receipt=canon({"schema":"finder-afsc-private-media-v1","pins_sha256":PINS,"rows":stored})
    out=root/"media.json"
    if out.exists():
        if out.read_bytes()!=receipt:raise ValueError("Existing media receipt differs")
    else:private_write(out,receipt)
    return {"images":len(stored),"bytes":sum(i["bytes"] for i in stored),
            "media_manifest_sha256":digest(receipt),"exact_source_bytes":True}


def conflict_screen(rows,stored,hashed):
    affected=set()
    counts=Counter()
    for i,a in enumerate(rows):
        for j,b in enumerate(rows[:i]):
            exact=stored[i]["sha256"]==stored[j]["sha256"]
            cross_video=a["group"][:3]!=b["group"][:3]
            if exact:
                counts["exact_pairs"]+=1
                affected.update((tuple(a["group"]),tuple(b["group"])))
            if cross_video:
                counts["cross_video_pairs"]+=1
                if a["group"][:2]!=b["group"][:2]:counts["cross_tow_pairs"]+=1
                if hash_candidate(hashed[i],hashed[j]):
                    counts["cross_video_hash_candidates"]+=1
                    if a["group"][:2]!=b["group"][:2]:counts["cross_tow_hash_candidates"]+=1
                    affected.update((tuple(a["group"]),tuple(b["group"])))
    remaining=[r["ordinal"] for r in rows if tuple(r["group"]) not in affected]
    tows=Counter(tuple(r["group"][:2]) for r in rows if r["ordinal"] in remaining and r["label"]==1)
    return remaining,{"pair_counts":dict(counts),"pairs_withheld":len(affected),
                      "remaining_pairs":len(remaining)//2,"remaining_tow_proxies":len(tows),
                      "remaining_pairs_per_tow_sorted":sorted(tows.values())}


def screen(root):
    rows,pins=inputs(root)
    raw=(root/"media.json").read_bytes()
    receipt=json.loads(raw)
    stored=receipt["rows"]
    if receipt["pins_sha256"]!=PINS or len(stored)!=len(rows):
        raise ValueError("Media receipt mismatch")
    hashed=[]
    for i,(row,pin,entry) in enumerate(zip(rows,pins,stored)):
        path=root/f"{i:03d}.png"
        if path.is_symlink() or path.stat().st_mode&0o077:
            raise ValueError("Unsafe media")
        media=path.read_bytes()
        if entry["ordinal"]!=i or check(media,row,pin)!=entry["sha256"]:
            raise ValueError("Media changed")
        with Image.open(io.BytesIO(media)) as im:
            hashed.append(fingerprints(im.convert("RGB")))
    remaining,aggregate=conflict_screen(rows,stored,hashed)
    private=canon({"schema":"finder-afsc-private-screen-v1","media_sha256":digest(raw),
                   "retained_ordinals":remaining})
    out=root/"screen.json"
    if out.exists():
        if out.read_bytes()!=private:raise ValueError("Private screen changed")
    else:private_write(out,private)
    return {"schema":"finder-afsc-stress-conflict-screen-v1","selection_sha256":SELECTION,
            "pins_sha256":PINS,"media_manifest_sha256":digest(raw),
            "private_screen_sha256":digest(private),"images":len(rows),**aggregate,
            "hash_candidates_confirmed_duplicates":False,"independence_certified":False,
            "photo_pixels_accessed":True,"scientific_validation":False,"species_validation":False,
            "training_performed":False}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("acquire","screen"))
    parser.add_argument("root",type=Path)
    args=parser.parse_args()
    print(json.dumps((acquire if args.command=="acquire" else screen)(args.root),
                     sort_keys=True,indent=2,allow_nan=False))
