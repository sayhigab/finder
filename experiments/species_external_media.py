"""Bounded materialization and conservative cross-source duplicate screening."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote
from urllib.request import urlopen

from PIL import Image, ImageDraw
from finder_audit.near_duplicates import perceptual_candidates
from finder_audit.geometric_duplicates import geometric_candidates
from species_pilot_media import load_selection as load_wcs, fetch_one as fetch_wcs
from species_pilot_selection import digest
from species_external_selection import QUOTAS, safe_path

SELECTED_SHA = "d413a6b052db5ff42485d8598bbeab571ae775a5788b0e82c11df215ac1544fc"
BASE = "https://storage.googleapis.com/public-datasets-lila/orinoquia-camera-traps/public/"
MAX_BYTES = 20*1024*1024
MAX_PIXELS = 40_000_000


def load_selection(path):
    if digest(path)!=SELECTED_SHA:
        raise ValueError("External selection digest mismatch")
    rows=json.loads(path.read_text())
    if Counter(r["category"] for r in rows)!=QUOTAS:
        raise ValueError("External quotas mismatch")
    return rows


def inspect(path):
    if not 0<path.stat().st_size<=MAX_BYTES:
        raise ValueError("Invalid file size")
    with Image.open(path) as im:
        if im.format not in {"JPEG","PNG","MPO"} or im.width*im.height>MAX_PIXELS:
            raise ValueError("Unexpected image format or dimensions")
        rgb=im.convert("RGB")
        pixel=hashlib.sha256(f"{im.width}x{im.height}:".encode()+rgb.tobytes()).hexdigest()
    return {"file_sha256":digest(path),"pixel_sha256":pixel}


def fetch_external(task):
    i,row,path=task
    if not safe_path(row["path"]):
        raise ValueError("Unsafe selected media path")
    try:
        if not path.exists():
            with urlopen(BASE+quote(row["path"],safe="/"),timeout=40) as f:
                if not f.geturl().startswith(BASE):
                    raise ValueError("Unexpected redirect")
                data=f.read(MAX_BYTES+1)
            if not 0<len(data)<=MAX_BYTES:
                raise ValueError("Invalid media length")
            temp=path.with_suffix(".part")
            temp.write_bytes(data)
            inspect(temp)
            temp.replace(path)
        return {"ordinal":i,"hashes":inspect(path)}
    except Exception as exc:
        return {"ordinal":i,"error":type(exc).__name__}


def excluded_endpoints(wcs_hashes,external_hashes,external_ordinals,dh,geo):
    n=len(wcs_hashes)
    exact=set()
    for key in ("file_sha256","pixel_sha256"):
        groups=defaultdict(list)
        for i,h in enumerate(wcs_hashes+external_hashes):
            groups[h[key]].append(i)
        for group in groups.values():
            if len(group)>1:
                exact.update(external_ordinals[i-n] for i in group if i>=n)
    near=set()
    for result in (dh,geo):
        if not result["search_complete"]:
            raise ValueError("Incomplete cross-source search")
        for pair in result["candidates"]:
            i,j=pair["first_sample"]-1,pair["second_sample"]-1
            if not 0<=i<n<=j<n+len(external_ordinals):
                raise ValueError("Unexpected pair indices")
            near.add(external_ordinals[j-n])
    return sorted(exact),sorted(near)


def contact(rows,paths,available,output):
    output.mkdir(exist_ok=True)
    for start in range(0,len(rows),12):
        sheet=Image.new("RGB",(1200,900),"white")
        draw=ImageDraw.Draw(sheet)
        for index in range(start,min(start+12,len(rows))):
            slot=index-start
            x,y=(slot%3)*400,(slot//3)*225
            draw.text((x+5,y+3),f"{index+1:04d} | {rows[index]['category']}",fill="black",font_size=15)
            if index+1 in available:
                with Image.open(paths[index]) as im:
                    rgb=im.convert("RGB")
                    rgb.thumbnail((395,199))
                    sheet.paste(rgb,(x+(400-rgb.width)//2,y+24))
            else:
                draw.text((x+10,y+60),"Unavailable",fill="black",font_size=16)
        sheet.save(output/f"{start+1:04d}.jpg",quality=91)


def run(selection,wcs_selection,output):
    rows=load_selection(selection)
    train=[r for r in load_wcs(wcs_selection) if r["split"]=="train"]
    if len(train)!=240:
        raise ValueError("Original WCS training superset mismatch")
    output.mkdir(parents=True,exist_ok=True)
    for folder in ("wcs","external"):
        (output/folder).mkdir(exist_ok=True)
    wp=[output/"wcs"/f"{i:04d}.jpg" for i in range(1,len(train)+1)]
    ep=[output/"external"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        w=list(pool.map(fetch_wcs,[(i,r,p) for i,(r,p) in enumerate(zip(train,wp),1)]))
        e=list(pool.map(fetch_external,[(i,r,p) for i,(r,p) in enumerate(zip(rows,ep),1)]))
    available=[r["ordinal"] for r in e if "hashes" in r]
    if not available:
        raise ValueError("No external media available")
    contact(rows,ep,set(available),output/"contact")
    samples=[SimpleNamespace(path=p,split="wcs") for p in wp]+[
        SimpleNamespace(path=ep[i-1],split="external") for i in available]
    possible=len(w)*len(available)
    dh=perceptual_candidates(samples,threshold=6,max_matches=possible,rank_secondary=True)
    geo=geometric_candidates(samples,max_pairs=possible,max_matches=possible)
    exact,near=excluded_endpoints(w,[r["hashes"] for r in e if "hashes" in r],available,dh,geo)
    private={"selection_sha256":SELECTED_SHA,"wcs_selection_sha256":digest(wcs_selection),
             "wcs_hashes":w,"external":e,"dhash":dh,"geometry":geo,
             "exact_external_excluded":exact,"near_external_excluded":near}
    path=output/"private-screen.json"
    path.write_text(json.dumps(private,sort_keys=True,indent=2)+"\n")
    summary={"selection_sha256":SELECTED_SHA,"private_screen_sha256":digest(path),
             "wcs_train_superset":len(w),"external_decoded":len(available),
             "external_unavailable":dict(Counter(r["error"] for r in e if "error" in r)),
             "cross_source_pairs":possible,"dhash_candidates":dh["candidate_count"],
             "geometry_candidates":geo["candidate_count"],"exact_external_excluded":len(exact),
             "near_external_excluded":len(near),"total_external_excluded":len(set(exact+near)),
             "geometry_featureless_pairs":geo["featureless_pairs"],"status":"review_required"}
    (output/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("selection","wcs-selection","output"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    run(a.selection,a.wcs_selection,a.output)
