"""Fetch pinned WCS gate cohort into a private directory; screen and review."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from types import SimpleNamespace

from PIL import Image, ImageDraw
from finder_audit.near_duplicates import perceptual_candidates
from finder_audit.geometric_duplicates import geometric_candidates
from species_pilot_selection import digest
from species_pilot_media import fetch_one, inspect_image, cross_split_exact

MIRROR = "https://lilawildlife.blob.core.windows.net/lila-wildlife/wcs-unzipped/"

SELECTED_SHA256 = "d2ac01d243dce9d902d676b8568558d37f5026ea6c7d6021b44cb96e76b174e0"


def load_selection(path):
    if digest(path) != SELECTED_SHA256:
        raise ValueError("Gate selection digest mismatch")
    return json.loads(path.read_text())


def contact(rows, paths, target):
    target.mkdir()
    for start in range(0, len(rows), 20):
        sheet = Image.new("RGB", (1600, 1000), "#202020")
        draw = ImageDraw.Draw(sheet)
        for idx,row in enumerate(rows[start:start+20]):
            i = start+idx
            left, top = idx%4*400, idx//4*200
            with Image.open(paths[i]) as src:
                im = src.convert("RGB")
            if row["bbox"]:
                x,y,w,h = row["bbox"]
                full = im.copy()
                full.thumbnail((195,168))
                ImageDraw.Draw(full).rectangle((x*full.width/im.width, y*full.height/im.height,
                                                (x+w)*full.width/im.width,(y+h)*full.height/im.height),
                                               outline="yellow",width=2)
                sheet.paste(full,(left,top+25))
                crop = im.crop((int(x),int(y),int(x+w+1),int(y+h+1)))
                crop.thumbnail((195,168))
                sheet.paste(crop,(left+200,top+25))
            else:
                im.thumbnail((390,168))
                sheet.paste(im,(left,top+25))
            draw.text((left+4,top+3),f'{i+1} {row["split"]} {row["label"]}',fill="white")
        sheet.save(target/f"{start+1:04d}.jpg",quality=85)


def screen(rows, paths, hashes):
    samples = [SimpleNamespace(path=p, split=r["split"]) for p,r in zip(paths,rows)]
    cross = sum(rows[i]["split"] != rows[j]["split"] for i in range(len(rows)) for j in range(i))
    dhash = perceptual_candidates(samples,threshold=6,max_matches=cross,rank_secondary=True)
    geometry = geometric_candidates(samples,max_pairs=cross,max_matches=cross)
    if not dhash["search_complete"] or not geometry["search_complete"]:
        raise ValueError("Incomplete duplicate screen")
    pairs = {tuple(sorted((p["first_sample"],p["second_sample"])))
             for result in (dhash,geometry) for p in result["candidates"]}
    for key in ("file_sha256","pixel_sha256"):
        groups = defaultdict(list)
        for i,h in enumerate(hashes,1):
            groups[h[key]].append(i)
        pairs.update((i,j) for group in groups.values() for i in group for j in group
                     if i<j and rows[i-1]["split"] != rows[j-1]["split"])
    return {"pairs": sorted(pairs),"cross_pairs":cross,
            "dhash_candidates":dhash["candidate_count"],
            "geometry_candidates":geometry["candidate_count"],
            "exact_cross_groups": {key:cross_split_exact(rows,hashes,key) for key in ("file_sha256","pixel_sha256")},
            "complete":True}


def fetch_with_mirror(task):
    try:
        return fetch_one(task), "gcp_or_preverified"
    except ValueError:
        # LILA explicitly lists this HTTPS mirror for the identical image path.
        return fetch_one(task,base=MIRROR), "azure"


def materialize(selection,output):
    rows = load_selection(selection)
    output.mkdir(parents=True,exist_ok=True)
    photos = output/"photos"
    photos.mkdir(exist_ok=True)
    paths = [photos/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        downloaded = list(pool.map(fetch_with_mirror,[(i,r,p) for i,(r,p) in enumerate(zip(rows,paths),1)]))
    hashes, sources = zip(*downloaded)
    data = {"selection_sha256":SELECTED_SHA256,"hashes":hashes,"sources":sources}
    (output/"private-hashes.json").write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
    contact(rows,paths,output/"contact")


def run_screen(selection,output):
    rows = load_selection(selection)
    hashes_file = output/"private-hashes.json"
    data = json.loads(hashes_file.read_text())
    paths = [output/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    if (data["selection_sha256"] != SELECTED_SHA256 or
            [inspect_image(p,r) for p,r in zip(paths,rows)] != data["hashes"]):
        raise ValueError("Media changed")
    result = screen(rows,paths,data["hashes"])
    result["selection_sha256"] = SELECTED_SHA256
    result["hashes_sha256"] = digest(hashes_file)
    file = output/"private-screen.json"
    file.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    summary = {k:v for k,v in result.items() if k!="pairs"}
    summary["candidate_union"] = len(result["pairs"])
    summary["screen_sha256"] = digest(file)
    (output/"screen-summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--screen",action="store_true")
    a = p.parse_args()
    (run_screen if a.screen else materialize)(a.selection,a.output)
