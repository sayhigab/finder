"""Fetch just the prelocked Oregon cohort and produce score-free review sheets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from species_oregon_selection import PIN, digest, safe_path, write
from species_pilot_media import inspect_image, MAX_BYTES
from species_expansion_media import contact

BASES=("https://storage.googleapis.com/public-datasets-lila/oregon-critters/",
       "https://lilawildlife.blob.core.windows.net/lila-wildlife/oregon-critters/")


def load_selection(path):
    if digest(path)!=PIN:
        raise ValueError("Oregon selection not locked")
    return json.loads(path.read_text())


def retrieve(task):
    row,target=task
    if not safe_path(row["path"]) or not 0<row["width"]*row["height"]<=40_000_000:
        raise ValueError("Unsafe image metadata")
    for base in BASES:
        temporary=target.with_suffix(".part")
        try:
            with urlopen(base+quote(row["path"],safe="/"),timeout=40) as src:
                if not src.geturl().startswith(base):
                    raise ValueError("Unexpected redirect")
                raw=src.read(MAX_BYTES+1)
            if not 0<len(raw)<=MAX_BYTES:
                raise ValueError("Invalid byte count")
            temporary.write_bytes(raw)
            hashes=inspect_image(temporary,row)
            temporary.replace(target)
            return {"hash":hashes,"source":"gcp" if base==BASES[0] else "azure"}
        except (OSError,ValueError):
            temporary.unlink(missing_ok=True)
    return {"hash":None,"source":"unavailable"}


def materialize(selection,out):
    rows=load_selection(selection)
    out.mkdir();(out/"photos").mkdir()
    paths=[out/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=10) as pool:
        records=list(pool.map(retrieve,zip(rows,paths)))
    write(out/"hashes.json",{"selection_sha256":PIN,"records":records})
    contact(rows,paths,records,out/"contact")
    print({"retrieved":sum(r["hash"] is not None for r in records),"selected":len(rows),
           "hashes_sha256":digest(out/"hashes.json")})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",required=True,type=Path);p.add_argument("--output",required=True,type=Path)
    a=p.parse_args();materialize(a.selection,a.output)
