"""Fetch only selected Island Conservation frames and produce private review sheets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from PIL import Image,ImageDraw
from species_gate_media import contact
from species_pilot_media import inspect_image,MAX_BYTES,MAX_PIXELS
from species_pilot_selection import digest
from species_presence_island_selection import safe_path

PIN="9015ce55a19705592a6190668bad648a5c47a296e6f0e1e0a2352674784cd126"
BASES=("https://storage.googleapis.com/public-datasets-lila/islandconservationcameratraps/public/",
       "https://lilawildlife.blob.core.windows.net/lila-wildlife/islandconservationcameratraps/public/")

def load(path):
    if digest(path)!=PIN:
        raise ValueError("Island selection hash mismatch")
    rows=json.loads(path.read_text())
    if len(rows)!=106:
        raise ValueError("Expected 53 camera pairs")
    return rows


def fetch(task):
    ordinal,row,target=task
    if not safe_path(row["path"]) or row["width"]*row["height"]>MAX_PIXELS:
        raise ValueError("Unsafe selected media metadata")
    for index,base in enumerate(BASES):
        try:
            with urlopen(base+quote(row["path"],safe="/"),timeout=40) as response:
                if not response.geturl().startswith(base):
                    raise ValueError("Unexpected redirect")
                data=response.read(MAX_BYTES+1)
            if not 0<len(data)<=MAX_BYTES:
                raise ValueError("Invalid byte count")
            temp=target.with_suffix(".part")
            temp.write_bytes(data)
            h=inspect_image(temp,row)
            temp.replace(target)
            return {"ordinal":ordinal,"hashes":h,"source":("gcp","azure")[index]}
        except (OSError,ValueError):
            continue
    return {"ordinal":ordinal,"unavailable":True}


def materialize(selection,output):
    rows=load(selection)
    output.mkdir()
    (output/"photos").mkdir()
    paths=[output/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        evidence=list(pool.map(fetch,[(i,r,p) for i,(r,p) in enumerate(zip(rows,paths),1)]))
    f=output/"hashes.json"
    f.write_text(json.dumps({"selection_sha256":PIN,"evidence":evidence},sort_keys=True,indent=2)+"\n")
    for i,ev in enumerate(evidence):
        if "hashes" not in ev:
            placeholder=Image.new("RGB",(rows[i]["width"],rows[i]["height"]),"black")
            ImageDraw.Draw(placeholder).text((10,10),"UNAVAILABLE",fill="white")
            placeholder.save(paths[i])
    contact(rows,paths,output/"contact")
    print(json.dumps({"selected":len(rows),"available":sum("hashes" in ev for ev in evidence),"hashes_sha256":digest(f)}))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    materialize(a.selection,a.output)
