"""Acquire and review the pinned paired cohort. Never replace inaccessible rows."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from species_gate_media import contact, fetch_with_mirror
from species_pilot_selection import digest

PIN="69a126a4ddabe48d001649ac11b8026635f3a8d6f72ca7d1ef86ebd48ae2b3a7"

def load(selection):
    if digest(selection)!=PIN:
        raise ValueError("Held-out selection mismatch")
    rows=json.loads(selection.read_text())
    if len(rows)!=70:
        raise ValueError("Expected 35 complete metadata pairs")
    return rows

def fetch(task):
    i,r,p=task
    try:
        h,s=fetch_with_mirror(task)
        return {"ordinal":i,"hashes":h,"source":s}
    except (ValueError,OSError):
        return {"ordinal":i,"unavailable":True}

def materialize(selection,output):
    rows=load(selection)
    output.mkdir()
    (output/"photos").mkdir()
    paths=[output/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        evidence=list(pool.map(fetch,[(i,r,p) for i,(r,p) in enumerate(zip(rows,paths),1)]))
    f=output/"hashes.json"
    f.write_text(json.dumps({"selection_sha256":PIN,"evidence":evidence},sort_keys=True,indent=2)+"\n")
    # Contact sheets preserve original ordinals, including gaps.
    from PIL import Image, ImageDraw
    for i,ev in enumerate(evidence):
        if ev.get("unavailable"):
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
