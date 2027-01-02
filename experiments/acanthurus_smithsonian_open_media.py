"""Discover exact fish titles in a pinned Smithsonian media metadata catalog."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import urllib.request

PLAN_SHA = "2555697af2b53691d6a064f4c2e596d9853d9dbf020bd7096c14e5edbe7bcccb"
CATALOG_SHA = "929caf23fbd6c2a1c879b07510b9507818c2461e772355cb21f6fa1b31ff2d95"
CATALOG_BYTES = 115850748
CATALOG_ETAG = '"a01b855479b75f0a151accab555b1a0f"'
CATALOG_URL = "https://data.source.coop/harvard-lil/smithsonian-open-access/search/metadata.parquet"
ORIGINAL = "https://smithsonian-open-access.s3-us-west-2.amazonaws.com/metadata/edan/"
TITLE = re.compile(r"^Acanthurus (bahianus|chirurgus|coeruleus)\b",re.I)
PART = re.compile(r"https://source\.coop/harvard-lil/smithsonian-open-access/metadata/edan/(nmnhfishes/[0-9a-f]{2}\.txt)")
PART_PINS = {
    "nmnhfishes/d7.txt": (5406182,"5b1073a03d4998a80fa764b1f7e085971ec0403d23d2eef4fc6daad6ee9d153b",'"ffb4ab5cab6d43915fc450fdca8e355f"'),
    "nmnhfishes/1f.txt": (5250457,"c6ee93058f6cbb22b2807948322a723221c1aae5a9ad40e0c60eeda6218ae1ca",'"ff7817a8fc040a1717ac8388eb0194c2"'),
}


def sha_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while chunk:=f.read(1024*1024):
            h.update(chunk)
    return h.hexdigest()


def partition_path(row):
    match=PART.fullmatch(row["metadata_url"])
    if not match:
        raise ValueError("Unexpected mirror partition")
    return match.group(1)


def catalog_candidates(path):
    import pyarrow.parquet as pq
    import pyarrow.compute as pc
    if path.stat().st_size!=CATALOG_BYTES or file_sha(path)!=CATALOG_SHA:
        raise ValueError("Catalog pin changed")
    pf=pq.ParquetFile(path)
    genus_units=Counter()
    target_units=Counter()
    candidates=[]
    columns=["unit_code","record_id","title","guid","metadata_url"]
    for batch in pf.iter_batches(batch_size=131072,columns=columns):
        mask=pc.match_substring_regex(batch.column(2),r"(?i)\bacanthurus\b")
        for row in batch.filter(pc.fill_null(mask,False)).to_pylist():
            genus_units[row["unit_code"]]+=1
            match=TITLE.match(row["title"])
            if match:
                target_units[(row["unit_code"],match.group(1).lower())]+=1
                if row["unit_code"]=="NMNHFISHES":
                    candidates.append(row)
    if len({r["record_id"] for r in candidates})!=len(candidates):
        raise ValueError("Duplicate candidate catalog IDs")
    return pf.metadata.num_rows,pf.num_row_groups,genus_units,target_units,candidates


def load_partition(path):
    n,digest,etag=PART_PINS[path]
    request=urllib.request.Request(ORIGINAL+path,headers={"If-Match":etag,"User-Agent":"Finder metadata audit"})
    with urllib.request.urlopen(request,timeout=45) as r:
        if r.headers.get("ETag")!=etag:
            raise ValueError("Original partition ETag changed")
        raw=r.read(n+1)
    if len(raw)!=n or sha_bytes(raw)!=digest:
        raise ValueError("Original partition content changed")
    return raw


def match_record(raw,candidate):
    needle=candidate["record_id"].encode()
    matches=[]
    for line in raw.splitlines():
        if needle not in line:
            continue
        obj=json.loads(line)
        d=obj.get("content",{}).get("descriptiveNonRepeating",{})
        if d.get("record_ID")==candidate["record_id"]:
            if (d.get("unit_code")!=candidate["unit_code"] or d.get("guid")!=candidate["guid"] or
                d.get("title",{}).get("content")!=candidate["title"]):
                raise ValueError("Mirror and original record differ")
            matches.append(obj)
    if len(matches)!=1:
        raise ValueError("Missing or ambiguous original record")
    return matches[0]


def project(obj):
    content=obj["content"]
    d=content["descriptiveNonRepeating"]
    struct=content["indexedStructured"]
    free=content["freetext"]
    published={x["content"] for x in free.get("publisher",[]) if x["label"]=="Published Name"}
    countries={x["L2"]["content"] for x in struct.get("geoLocation",[])
               if x.get("L2",{}).get("type")=="Country"}
    title=d["title"]["content"]
    if title not in published or title not in struct.get("scientific_name",[]):
        raise ValueError("Published name not confirmed")
    media=d.get("online_media",{}).get("media",[])
    if d.get("online_media",{}).get("mediaCount")!=len(media):
        raise ValueError("Incomplete media count")
    ids=set()
    rad=set()
    for item in media:
        if item.get("usage",{}).get("access")=="CC0" and item.get("type")=="Images":
            ident=item.get("guid")
            if not isinstance(ident,str) or not ident:
                raise ValueError("Missing individual-media identifier")
            ids.add(ident)
            if re.search(r"\bRAD\d+|_RAD\d+",item.get("id",""),re.I):
                rad.add(ident)
    return countries,ids,rad


def aggregate(records):
    counts=Counter()
    assets=set()
    rad=set()
    for obj in records:
        countries,ids,rads=project(obj)
        counts["matched_records"]+=1
        counts["country_brazil_records"]+=int(countries=={"Brazil"})
        counts["country_haiti_records"]+=int(countries=={"Haiti"})
        counts["cc0_image_record_links"]+=len(ids)
        assets.update(ids)
        rad.update(rads)
    return {**dict(counts),"unique_cc0_media":len(assets),
            "unique_rad_name_media":len(rad),
            "duplicated_cc0_media_links":counts["cc0_image_record_links"]-len(assets)}


def run(plan,catalog):
    if file_sha(plan)!=PLAN_SHA:
        raise ValueError("Frozen plan changed")
    n,groups,genus,target,candidates=catalog_candidates(catalog)
    paths={partition_path(c) for c in candidates}
    if paths!=set(PART_PINS) or len(paths)>30 or sum(PART_PINS[p][0] for p in paths)>180_000_000:
        raise ValueError("Unexpected metadata partition set or budget")
    records=[]
    for p in sorted(paths):
        raw=load_partition(p)
        for candidate in candidates:
            if partition_path(candidate)==p:
                records.append(match_record(raw,candidate))
    return {"schema":"finder-acanthurus-smithsonian-open-media-v1","plan_sha256":PLAN_SHA,
            "catalog_bytes":CATALOG_BYTES,"catalog_sha256":CATALOG_SHA,"catalog_etag":CATALOG_ETAG,
            "catalog_records":n,"catalog_row_groups":groups,"genus_title_counts_by_unit":dict(genus),
            "target_title_counts_by_unit":{f"{unit}:{s}":count for (unit,s),count in target.items()},
            "target_title_counts_nmnhfishes":{s:target[("NMNHFISHES",s)] for s in ("bahianus","chirurgus","coeruleus")},
            "partitions":len(paths),"original_metadata_bytes":sum(PART_PINS[p][0] for p in paths),
            "original_partition_sha256":sorted(PART_PINS[p][1] for p in paths),
            "original_media":aggregate(records),"photo_pixels_accessed":False,
            "model_eligible":False,"independence_certified":False,"scientific_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("catalog",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.plan,a.catalog),indent=2,sort_keys=True,allow_nan=False))
