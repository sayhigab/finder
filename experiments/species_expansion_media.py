"""Retrieve only the locked expansion cohort. Missing files are not replaced."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from PIL import Image, ImageDraw
from species_gate_media import fetch_with_mirror
from species_pilot_media import inspect_image
from species_pilot_selection import digest
from species_expansion_selection import encoded

PIN = "a479690ced7649e399057e2d883742472c106e3e02b0c3207366874d14980c83"


def load_selection(path, pin=PIN):
    if digest(path) != pin:
        raise ValueError("Expansion selection digest mismatch")
    return json.loads(path.read_text())


def retrieve(task):
    try:
        hash_, source = fetch_with_mirror(task)
        return {"hash": hash_, "source": source}
    except ValueError:
        return {"hash": None, "source": "unavailable"}


def contact(rows, paths, records, target):
    target.mkdir()
    for start in range(0, len(rows), 20):
        sheet = Image.new("RGB", (1600, 1000), "#202020")
        draw = ImageDraw.Draw(sheet)
        for j, row in enumerate(rows[start:start+20]):
            i = start + j
            left, top = j % 4 * 400, j // 4 * 200
            draw.text((left+4, top+3), f'{i+1} {row["label"]}', fill="white")
            if records[i]["hash"] is None:
                draw.text((left+4, top+70), "UNAVAILABLE", fill="white")
                continue
            if inspect_image(paths[i], row) != records[i]["hash"]:
                raise ValueError("Media changed")
            with Image.open(paths[i]) as src:
                im = src.convert("RGB")
            if row["bbox"] is not None:
                x,y,w,h = row["bbox"]
                full = im.copy()
                full.thumbnail((195,168))
                ImageDraw.Draw(full).rectangle((x*full.width/im.width,y*full.height/im.height,
                                                (x+w)*full.width/im.width,(y+h)*full.height/im.height),
                                               outline="yellow",width=2)
                sheet.paste(full,(left,top+25))
                crop = im.crop((int(x),int(y),int(x+w+1),int(y+h+1)))
                crop.thumbnail((195,168))
                sheet.paste(crop,(left+200,top+25))
            else:
                im.thumbnail((390,168))
                sheet.paste(im,(left,top+25))
        sheet.save(target/f"{start+1:04d}.jpg",quality=85)


def materialize(selection, output, pin=PIN):
    rows = load_selection(selection, pin)
    output.mkdir(parents=True)
    (output/"photos").mkdir()
    paths = [output/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    with ThreadPoolExecutor(max_workers=10) as pool:
        records = list(pool.map(retrieve, [(i,r,p) for i,(r,p) in enumerate(zip(rows,paths),1)]))
    (output/"hashes.json").write_text(encoded({"selection_sha256":pin,"records":records}))
    contact(rows, paths, records, output/"contact")
    print(encoded({"selection_sha256":pin,"hashes_sha256":digest(output/"hashes.json"),
                   "retrieved":sum(r["hash"] is not None for r in records),"selected":len(rows)}))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--selection",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    materialize(a.selection,a.output)
