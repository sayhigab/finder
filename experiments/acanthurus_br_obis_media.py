"""OBIS area 26 associatedMedia scan; source metadata only, not photos."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import urllib.parse
import urllib.request

API="https://api.obis.org/v3/occurrence"
TAXA={159578:"Acanthurus bahianus",159580:"Acanthurus chirurgus",159581:"Acanthurus coeruleus"}
FIELDS="id,scientificName,associatedMedia,dataset_id,basisOfRecord,occurrenceID,license"


def fetch(params):
    with urllib.request.urlopen(API+"?"+urllib.parse.urlencode(params),timeout=30) as resp:
        raw=resp.read(8_000_001)
    if len(raw)>8_000_000:raise ValueError("page byte limit")
    return json.loads(raw)


def scan(tid,name,get=fetch):
    query={"taxonid":tid,"areaid":"26","size":1000,"fields":FIELDS}
    total=None;after=None;seen=set();counts=Counter();datasets=Counter();media=Counter();hosts=Counter()
    pages=0
    for _ in range(19):
        d=get({**query,**({"after":after} if after else {})})
        n=d["total"];rows=d["results"];pages+=1
        if total is None:total=n
        if type(n) is not int or n!=total or not isinstance(rows,list) or len(rows)>1000 or not 0<=total<=18000:
            raise ValueError("count mismatch or limit")
        for row in rows:
            oid=row["id"]
            if not isinstance(oid,str) or not oid or oid in seen:
                raise ValueError("missing or duplicate ID")
            seen.add(oid)
            ds=row.get("dataset_id","unknown");datasets[ds]+=1
            if row.get("scientificName")!=name:counts["verbatim_name_differs"]+=1
            a=row.get("associatedMedia")
            if isinstance(a,str) and a.strip():
                counts["nonempty_associatedMedia"]+=1;media[ds]+=1
                for url in a.split("|"):
                    host=urllib.parse.urlsplit(url.strip()).hostname
                    if host:hosts[host.lower()]+=1
            elif a is not None and not isinstance(a,str):counts["other_media_field_type"]+=1
        if len(seen)==total:break
        if not rows or len(seen)>total:raise ValueError("incomplete pagination")
        after=rows[-1]["id"]
    else:raise ValueError("page count limit")
    return {"total":total,"pages":pages,"datasets":len(datasets),
            "counts":dict(counts),"media_datasets":dict(media),"media_hosts":dict(hosts)}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__);parser.parse_args()
    with ThreadPoolExecutor(3) as pool:
        result=dict(zip(TAXA.values(),pool.map(lambda kv:scan(*kv),TAXA.items())))
    print(json.dumps({"schema":"finder-acanthurus-br-obis-media-v1","areaid":"26",
                      "fields":FIELDS,"species":result,"photo_pixels_accessed":False,
                      "model_eligible":False,"scientific_validation":False},sort_keys=True,indent=2))
