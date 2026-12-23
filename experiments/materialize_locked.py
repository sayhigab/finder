"""Materialize the exact locked selection locally; retain rights and source hashes.

Caltech Camera Traps, Beery et al., ECCV 2018 (CDLA-Permissive-1.0).
https://lila.science/datasets/caltech-camera-traps
The private output contains resized copies and attribution; do not commit it.
"""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from PIL import Image

BASE="https://storage.googleapis.com/public-datasets-lila/caltech-unzipped/cct_images/"

def download_image(record,folder):
    name=record["file_name"]
    if Path(name).name!=name or not name.lower().endswith(".jpg"):
        raise ValueError("Unexpected image filename")
    url=BASE+name
    with urlopen(url,timeout=35) as response:
        raw=response.read(10_000_001)
    if len(raw)>10_000_000:
        raise ValueError("Image exceeds download limit")
    with Image.open(BytesIO(raw)) as source:
        if source.size!=(record["width"],record["height"]):
            raise ValueError("Image dimensions differ from metadata")
        decoded=source.convert("RGB")
        original_digest=hashlib.sha256(str(decoded.size).encode()+decoded.tobytes()).hexdigest()
        ow,oh=decoded.size
        decoded.thumbnail((320,320),Image.Resampling.LANCZOS)
        w,h=decoded.size
        x,y,bw,bh=record["bbox"]
        box=(max(0,math.floor(x*w/ow)),max(0,math.floor(y*h/oh)),
             min(w,math.ceil((x+bw)*w/ow)),min(h,math.ceil((y+bh)*h/oh)))
        dst="images/"+Path(name).stem+".png"
        decoded.save(folder/dst)
        resized_digest=hashlib.sha256(str(decoded.size).encode()+decoded.tobytes()).hexdigest()
    return {"record":record,"image":dst,"bbox":box,"original_sha256":hashlib.sha256(raw).hexdigest(),
            "original_decoded_sha256":original_digest,"resized_decoded_sha256":resized_digest,
            "source":url,"modification":"Resized RGB PNG"}

def deduplicate(records):
    seen=set()
    filtered=[]
    removed=[]
    for item in records:
        rec=item["record"]
        digests=(item["original_decoded_sha256"],item["resized_decoded_sha256"])
        if rec["role"]!="train" and any(d in seen for d in digests):
            removed.append({"role":rec["role"],"image_id":rec["image_id"],"reason":"exact_decoded_duplicate"})
        else:
            filtered.append(item)
        seen.update(digests)
    return filtered,removed

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--selection",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    if args.output.exists(): p.error("Choose a new output directory")
    data=json.loads(args.selection.read_text())
    rows=data["selected"]
    expected={"train":150,"seen_test":50,"heldout_test":200}
    if Counter(r["role"] for r in rows)!=expected or len({r["sequence"] for r in rows})!=400:
        raise ValueError("Locked selection differs from protocol")
    groups={role:sorted({r["group"] for r in rows if r["role"]==role}) for role in expected}
    if groups["train"]!=groups["seen_test"] or set(groups["train"])&set(groups["heldout_test"]):
        raise ValueError("Unexpected camera membership")
    aliases={g:f"known-{i+1}" for i,g in enumerate(groups["train"])}
    aliases.update({g:f"holdout-{i+1}" for i,g in enumerate(groups["heldout_test"])})
    args.output.mkdir(parents=True)
    (args.output/"images").mkdir()
    with ThreadPoolExecutor(max_workers=12) as pool:
        items=list(pool.map(lambda r:download_image(r,args.output),rows))
    # Fixed ordering: training first, seen test second, held-out last. No outcome-based selection.
    rank={"train":0,"seen_test":1,"heldout_test":2}
    items.sort(key=lambda item:rank[item["record"]["role"]])
    keep,removed=deduplicate(items)
    (args.output/"private_credits.json").write_text(json.dumps({"selection_sha256":hashlib.sha256(args.selection.read_bytes()).hexdigest(),
        "items":items,"removed":removed},indent=2))
    with (args.output/"manifest.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.writer(f)
        writer.writerow(["image","label","split","group","sequence","x0","y0","x1","y1"])
        for item in keep:
            r=item["record"]
            writer.writerow([item["image"],r["label"],"train" if r["role"]=="train" else "test",
                             aliases[r["group"]],r["sequence"],*item["bbox"]])
    result={"original_counts":expected,"retained_counts":dict(Counter(i["record"]["role"] for i in keep)),
            "removed_exact_test_duplicates":len(removed),
            "complete_support":not removed,"n_train_cameras":len(groups["train"]),
            "n_holdout_cameras":len(groups["heldout_test"])}
    (args.output/"preflight.json").write_text(json.dumps(result,indent=2))
    print(result)
    if removed:
        print("Locked support changed; report attrition and mark protocol incomplete before evaluation.")

if __name__=="__main__": main()
