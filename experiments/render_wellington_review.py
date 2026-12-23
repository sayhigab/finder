"""Build private alias-only contact sheets from the predetermined review selection."""
import argparse
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from wellington_geometry import TRANSFORMS


def render(work, output):
    work,output=Path(work),Path(output)
    rows=json.loads((work/"review_selection.json").read_text())
    output.mkdir(exist_ok=False)
    if len(rows)>12:
        raise ValueError("Too many selected review pairs")
    for start in range(0,len(rows),3):
        batch=rows[start:start+3]
        sheet=Image.new("RGB",(1100,420*len(batch)),(245,245,245))
        draw=ImageDraw.Draw(sheet)
        for index,row in enumerate(batch,start+1):
            i,j=row["first_sample"],row["second_sample"]
            if not 1<=i<=48 or not 49<=j<=240:
                raise ValueError("Unexpected pair ordinal")
            k,variant=divmod(j-49,len(TRANSFORMS))
            name=TRANSFORMS[variant]
            suffix=".jpg" if name in {"half_jpeg25","crop50_rotate25_half_jpeg40"} else ".png"
            files=[work/f"source-{i:03d}.jpg",work/f"query-{k+1:03d}-{name}{suffix}"]
            y=420*(index-start-1)
            draw.text((10,y+5),f"Pair {index} | {row['scope']} | original reference (left) and query (right)",fill="black")
            for col,path in enumerate(files):
                with Image.open(path) as image:
                    preview=ImageOps.contain(image.convert("RGB"),(530,390))
                    sheet.paste(preview,(col*550+(550-preview.width)//2,y+25+(390-preview.height)//2))
        sheet.save(output/f"sheet-{start//3+1:02d}.png")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--work",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    render(args.work,args.output)
