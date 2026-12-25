"""Build private ordinal-only contact sheets; never publish these images."""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw
from species_pilot_media import load_selection, inspect_image


def contact_sheets(selection, media, output):
    rows = load_selection(selection)
    output.mkdir(parents=True, exist_ok=True)
    for start in range(0, len(rows), 20):
        sheet = Image.new("RGB", (1600, 1000), "#202020")
        draw = ImageDraw.Draw(sheet)
        for idx, row in enumerate(rows[start:start+20]):
            i = start+idx
            left, top = idx%4*400, idx//4*200
            path = media / "photos" / f"{i+1:04d}.jpg"
            inspect_image(path, row)
            with Image.open(path) as src:
                im = src.convert("RGB")
            if row["bbox"]:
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
            draw.text((left+4,top+3),f'{i+1} {row["split"]} {row["label"]}',fill="white")
        sheet.save(output / f"{start+1:04d}.jpg",quality=85)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("selection","media","output"):
        p.add_argument("--"+key,required=True,type=Path)
    a=p.parse_args()
    contact_sheets(a.selection,a.media,a.output)
