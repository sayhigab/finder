"""Fixed independent wildlife-copy challenge; outputs aggregate results only."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import quote
from urllib.request import urlopen
import zipfile

from PIL import Image, __version__ as pillow_version
import numpy as np
from finder_audit.core import Sample
from finder_audit.provenance import file_sha256, stable_digest
from finder_audit.near_duplicates import perceptual_candidates
from finder_audit.geometric_duplicates import geometric_candidates

METADATA_SHA="fea4a44eba4132f99322407112e46b05b2d4d6ec765f2ac637977c184590528e"
BASE="https://storage.googleapis.com/public-datasets-lila/wellington-unzipped/images/"
LABELS=(1,3)
TRANSFORMS=("half_jpeg25","crop60","rotate30","crop50_rotate25_half_jpeg40")
MAX_BYTES=16*1024**2
MAX_PIXELS=40_000_000


def rank(kind,key):
    return hashlib.sha256(f"42:{kind}:{key}".encode()).hexdigest(),key


def select(data):
    cats={c["id"]:c["name"] for c in data["categories"]}
    if any(cats.get(k)!=v for k,v in ((1,"cat"),(3,"hedgehog"))):
        raise ValueError("Unexpected source category map")
    annotations=defaultdict(list)
    for row in data["annotations"]:
        annotations[row["image_id"]].append(row["category_id"])
    ids=set()
    grouped=defaultdict(list)
    for image in data["images"]:
        if image["id"] in ids:
            raise ValueError("Duplicate source image ID")
        ids.add(image["id"])
        grouped[image["seq_id"]].append(image)
    locations=defaultdict(lambda: defaultdict(list))
    for seq,frames in grouped.items():
        if not isinstance(seq,str) or not seq or len(frames)!=3:
            continue
        locs={r["location"] for r in frames}
        if len(locs)!=1 or not next(iter(locs)) or {r["frame_num"] for r in frames}!={0,1,2}:
            continue
        labels=[annotations[r["id"]] for r in frames]
        if not (all(len(x)==1 for x in labels) and labels[0]==labels[1]==labels[2]
                and labels[0][0] in LABELS):
            continue
        r=next(x for x in frames if x["frame_num"]==0)
        if (not re.fullmatch(r"[A-Za-z0-9_-]+\.[Jj][Pp][Ee]?[Gg]",r["file_name"])
                or type(r["width"]) is not int or type(r["height"]) is not int
                or min(r["width"],r["height"])<512 or r["width"]*r["height"]>MAX_PIXELS):
            continue
        locations[r["location"]][labels[0][0]].append({
            "id":r["id"],"file_name":r["file_name"],"location":r["location"],
            "sequence":seq,"category":labels[0][0],"width":r["width"],"height":r["height"]})
    eligible=sorted((k for k,g in locations.items() if all(len(g[c])>=2 for c in LABELS)),
                    key=lambda k:rank("location",k))
    if len(eligible)<12:
        raise ValueError("Insufficient qualifying location keys")
    rows=[r for loc in eligible[:12] for c in LABELS
          for r in sorted(locations[loc][c],key=lambda r:rank("sequence",r["sequence"]))[:2]]
    if len({r["file_name"] for r in rows})!=48:
        raise ValueError("Selected filenames are not unique")
    return rows


def metadata(path):
    if file_sha256(path)!=METADATA_SHA:
        raise ValueError("Metadata archive SHA-256 mismatch")
    with zipfile.ZipFile(path) as z:
        if z.namelist()!=["wellington_camera_traps.json"]:
            raise ValueError("Unexpected metadata member")
        return json.loads(z.read("wellington_camera_traps.json"))


def pixel_digest(im):
    h=hashlib.sha256()
    h.update(str(im.size).encode())
    h.update(im.tobytes())
    return h.hexdigest()


def fetch_one(args):
    i,row,root=args
    path=root/f"source-{i:03d}.jpg"
    if not path.exists():
        with urlopen(BASE+quote(row["file_name"]),timeout=45) as response:
            data=response.read(MAX_BYTES+1)
        if len(data)>MAX_BYTES:
            raise ValueError("Oversized source image")
        path.write_bytes(data)
    if path.stat().st_size>MAX_BYTES:
        raise ValueError("Oversized local source image")
    with Image.open(path) as im:
        if (im.format!="JPEG" or getattr(im,"n_frames",1)!=1
                or im.size!=(row["width"],row["height"])):
            raise ValueError("Source raster does not match pinned metadata")
        digest=pixel_digest(im.convert("RGB"))
    return path,file_sha256(path),digest


def transformed(im,name):
    def half(x):
        return x.resize((max(1,x.width//2),max(1,x.height//2)),Image.Resampling.LANCZOS)
    def crop(x,fraction):
        dx,dy=int(x.width*fraction),int(x.height*fraction)
        return x.crop((dx,dy,x.width-dx,x.height-dy))
    if name=="half_jpeg25":
        return half(im),{"format":"JPEG","quality":25}
    if name=="crop60":
        return crop(im,.2),{"format":"PNG"}
    if name=="rotate30":
        return im.rotate(30,resample=Image.Resampling.BICUBIC,expand=True,fillcolor=(0,0,0)),{"format":"PNG"}
    if name=="crop50_rotate25_half_jpeg40":
        return half(crop(im,.25).rotate(25,resample=Image.Resampling.BICUBIC,expand=True,
                                      fillcolor=(0,0,0))),{"format":"JPEG","quality":40}
    raise ValueError("Unexpected transform")


def materialize(rows,root):
    root.mkdir(parents=True,exist_ok=True)
    cohort=stable_digest(rows)
    lock=root/"cohort.json"
    if lock.exists() and json.loads(lock.read_text())!=rows:
        raise ValueError("Local cohort does not match selection")
    if not lock.exists():
        lock.write_text(json.dumps(rows,indent=2))
    with ThreadPoolExecutor(max_workers=8) as pool:
        files=list(pool.map(fetch_one,((i,r,root) for i,r in enumerate(rows,1))))
    if len(set(f[2] for f in files))!=len(files):
        raise ValueError("Exact decoded-pixel duplicate among source images")
    inventory={"cohort_sha256":cohort,"ordered_source_sha256_digest":stable_digest([f[1] for f in files])}
    inventory_path=root/"source_inventory.json"
    if inventory_path.exists() and json.loads(inventory_path.read_text())!=inventory:
        raise ValueError("Source bytes have changed since first verified materialization")
    inventory_path.write_text(json.dumps(inventory,indent=2))
    refs,queries=[],[]
    query_sources,transform_names=[],[]
    for i,(row,(path,_,_)) in enumerate(zip(rows,files),1):
        group=f"location-{(i-1)//4+1:02d}"
        seq=f"event-{i:03d}"
        refs.append(Sample(path,"source", "train",group,seq,(0,0,row["width"],row["height"])))
        with Image.open(path) as src:
            im=src.convert("RGB")
            for name in TRANSFORMS:
                derived,options=transformed(im,name)
                ext=".jpg" if options["format"]=="JPEG" else ".png"
                qpath=root/f"query-{i:03d}-{name}{ext}"
                derived.save(qpath,**options)
                queries.append(Sample(qpath,"source","test",group,seq,(0,0,*derived.size)))
                query_sources.append(i)
                transform_names.append(name)
    return refs,queries,query_sources,transform_names,inventory


def exact_pixel_overlap(refs,queries):
    references=Counter()
    generated=Counter()
    for rows,counts in ((refs,references),(queries,generated)):
        for sample in rows:
            with Image.open(sample.path) as im:
                counts[pixel_digest(im.convert("RGB"))]+=1
    shared=references.keys()&generated.keys()
    return {"cross_partition_exact_pixel_pairs":sum(references[h]*generated[h] for h in shared),
            "cross_partition_shared_pixel_hashes":len(shared)}


def evaluate(refs,queries,query_sources,transform_names):
    n=len(refs); positive={(source,n+j) for j,source in enumerate(query_sources,1)}
    other_same={(i,n+j) for i,r in enumerate(refs,1) for j,q in enumerate(queries,1)
                if r.group==q.group and i!=query_sources[j-1]}
    other_cross={(i,n+j) for i,r in enumerate(refs,1) for j,q in enumerate(queries,1)
                 if r.group!=q.group}
    results={}
    geometry_review=[]
    for method in ("dhash","phash","geometry"):
        if method=="geometry":
            result=geometric_candidates(refs+queries,max_pairs=100_000,max_matches=100_000)
        else:
            result=perceptual_candidates(refs+queries,threshold=6,method=method,
                                      max_comparisons=100_000,max_matches=100_000)
        if not result["search_complete"]:
            raise ValueError("Incomplete candidate search")
        edges={(r["first_sample"],r["second_sample"]) for r in result["candidates"]}
        if len(edges)!=result["candidate_count"] or not edges<=positive|other_same|other_cross:
            raise ValueError("Invalid cross-partition pair set")
        hits=edges&positive
        by_transform={name:{"n":transform_names.count(name),"found":sum(
            transform_names[j-n-1]==name for _,j in hits)} for name in TRANSFORMS}
        for v in by_transform.values():
            v["recall"]=v["found"]/v["n"]
        results[method]={"known_copy_matches":len(hits),"known_copy_total":len(positive),
                         "known_copy_recall":len(hits)/len(positive),"candidate_count":len(edges),
                         "other_source_within_location":{"hits":len(edges&other_same),"pairs":len(other_same)},
                         "other_source_across_location":{"hits":len(edges&other_cross),"pairs":len(other_cross)},
                         "by_transform":by_transform,
                         "search":{k:v for k,v in result.items() if k!="candidates"}}
        if method=="geometry":
            for scope,subset in (("within_location",edges&other_same),("across_location",edges&other_cross)):
                pairs=sorted(subset,key=lambda x:rank("review",f"{x[0]}:{x[1]}"))[:6]
                geometry_review.extend({"scope":scope,"first_sample":i,"second_sample":j} for i,j in pairs)
    return results,geometry_review


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--metadata",required=True,type=Path)
    p.add_argument("--work",required=True,type=Path,help="Private local image workspace")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    rows=select(metadata(args.metadata))
    refs,queries,sources,names,inventory=materialize(rows,args.work)
    results,review=evaluate(refs,queries,sources,names)
    (args.work/"review_selection.json").write_text(json.dumps(review,indent=2))
    result={"scope":"independent_wellington_known_transform_challenge",
            "metadata_sha256":METADATA_SHA,**inventory,"source_count":len(refs),
            "query_count":len(queries),"metadata_location_keys":len({r["location"] for r in rows}),
            "cross_partition_pairs":len(refs)*len(queries),"source_pixel_duplicates":0,
            "exact_pixel_overlap":exact_pixel_overlap(refs,queries),
            "versions":{"numpy":np.__version__,"Pillow":pillow_version},"methods":results,
            "provisional_review_selection_count":len(review),
            "limitations":["Other-source pairs are not confirmed visual negatives.",
                "Transformations are generated from real new wildlife source images, not natural copy labels.",
                "Sequence labels do not establish animals present in an individual image."]}
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2); f.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
