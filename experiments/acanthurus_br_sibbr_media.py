"""Audit SiBBr's indexed images, using only original-source metadata."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request

from acanthurus_br_eez_metadata import BBOX, fetch, photo_ids, projection

PLAN = "6a50cd0b8b66bdb4ebdb68825c40a1e8ffdd1bb6110b3129909a522789ea0700"
BIE = "https://bie-webservice.sibbr.gov.br/bie-index/search"
PROFILE = "https://bie-webservice.sibbr.gov.br/bie-index/species/"
BIO = "https://biocache-service.sibbr.gov.br/biocache-service/occurrences/search"
INAT = "https://api.inaturalist.org/v1/observations"
GBIF = "https://api.gbif.org/v1/occurrence/search"
DATASET = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
TAXA = {
    "Acanthurus bahianus": ("QT9", "Acanthurus bahianus Castelnau, 1855", 1032318, 5209181),
    "Acanthurus chirurgus": ("H3H4", "Acanthurus chirurgus (Bloch, 1787)", 121195, 5209174),
    "Acanthurus coeruleus": ("9VSB", "Acanthurus coeruleus Bloch & Schneider, 1801", 121196, 5209188),
}
ORIG = re.compile(r"https://www\.inaturalist\.org/observations/([1-9][0-9]*)/?$")
RESOURCES = {
    "dr1534": "CC-BY 4.0 (Int)",
    "dr1535": "CC0",
    "dr1536": "CC-BY-NC 4.0 (Int)",
}


def get(url, params):
    req = urllib.request.Request(url+"?"+urllib.parse.urlencode(params), headers={"User-Agent":"Finder metadata audit"})
    with urllib.request.urlopen(req,timeout=45) as resp:
        raw=resp.read(20_000_001)
    if len(raw)>20_000_000:
        raise ValueError("Metadata byte limit")
    return json.loads(raw)


def indexed_media(query, guid, fullname, direction):
    initial=get(BIO,{"q":query,"pageSize":1,"facets":"multimedia"})
    facet={f["label"]:f["count"] for v in initial["facetResults"]
           if v["fieldName"]=="multimedia" for f in v["fieldResult"]}
    total=initial["totalRecords"]
    n=facet.get("Image",0)
    if type(total) is not int or type(n) is not int or not 0<=n<=1000 or sum(facet.values())!=total:
        raise ValueError("Unexpected SiBBr facet totals")
    rows={}
    for offset in range(0,max(n,1),100):
        d=get(BIO,{"q":query,"fq":"multimedia:Image","pageSize":100,
                   "startIndex":offset,"sort":"id","dir":direction})
        page=d["occurrences"]
        if d["totalRecords"]!=n or len(page)!=min(100,n-offset):
            raise ValueError("Unstable or incomplete media listing")
        for row in page:
            uuid=row.get("uuid")
            if (not isinstance(uuid,str) or not uuid or uuid in rows or
                row.get("taxonConceptID")!=guid or row.get("scientificName")!=fullname or
                row.get("taxonRank")!="species" or "Image" not in (row.get("multimedia") or [])):
                raise ValueError("Duplicate or mixed-concept media record")
            rows[uuid]=row
    return total,facet,rows


def origin_id(row):
    match=ORIG.fullmatch(row.get("occurrenceID") or "")
    if not match or row.get("references")!=row.get("occurrenceID"):
        return None
    oid=int(match.group(1))
    if row.get("raw_institutionCode")!="iNaturalist" or str(row.get("raw_catalogNumber"))!=str(oid):
        return None
    return oid


def source_lookup(ids):
    out={}
    for start in range(0,len(ids),35):
        batch=ids[start:start+35]
        d=get(INAT,{"id":",".join(map(str,batch)),"per_page":100})
        rows=d["results"]
        if d["total_results"]!=len(rows) or len(rows)>len(batch):
            raise ValueError("Incomplete source lookup")
        for row in rows:
            oid=row.get("id")
            if oid not in batch or oid in out:
                raise ValueError("Unexpected source ID")
            out[oid]=row
        time.sleep(1)
    return out


def gbif_ids(tid):
    d=get(GBIF,{"taxonKey":tid,"country":"BR","mediaType":"StillImage",
                 "datasetKey":DATASET,"limit":300})
    if d["count"]!=len(d["results"]) or not d.get("endOfRecords"):
        raise ValueError("Incomplete GBIF listing")
    ids=set()
    for row in d["results"]:
        match=ORIG.fullmatch(row.get("occurrenceID") or "")
        if not match or int(match.group(1)) in ids:
            raise ValueError("Unresolved or duplicate GBIF original ID")
        ids.add(int(match.group(1)))
    return ids


def aggregate(rows, source, bbox, gbif, name, tid):
    out=Counter({k:0 for k in ("unresolved_original","duplicate_original",
        "index_resource_license_mismatch","strict_source_outside_bbox_and_gbif")})
    licenses=Counter()
    providers=Counter()
    media=set()
    original={}
    for row in rows.values():
        providers[row.get("dataResourceUid") or "missing"]+=1
        licenses[row.get("license") or "missing"]+=1
        if RESOURCES.get(row.get("dataResourceUid"))!=row.get("license"):
            out["index_resource_license_mismatch"]+=1
        if row.get("country")=="Brazil":out["country_brazil"]+=1
        if row.get("basisOfRecord")=="HUMAN_OBSERVATION":out["human_observation"]+=1
        imgs=row.get("images") or []
        out["indexed_image_links"]+=len(imgs)
        media.update(imgs)
        oid=origin_id(row)
        if oid is None:
            out["unresolved_original"]+=1
            continue
        if oid in original:
            out["duplicate_original"]+=1
            continue
        original[oid]=row
    out["unique_indexed_images"]=len(media)
    out["unique_inat_originals"]=len(original)
    out["gbif_original_overlap"]=len(set(original)&gbif)
    out["bbox_original_overlap"]=len(set(original)&set(bbox))
    out["original_missing_from_current_source"]=len(set(original)-set(source))
    out["current_source_returned"]=len(source)
    out["gbif_total"]=len(gbif)
    out["bbox_total"]=len(bbox)
    new_ids=set()
    for oid,current in source.items():
        idx=original[oid]
        permit=photo_ids(current)
        if permit:
            out["source_with_permissive_photo"]+=1
            if idx.get("license")=="CC-BY-NC 4.0 (Int)":
                out["nc_index_with_permissive_source_photo"]+=1
        elif idx.get("license") in ("CC0","CC-BY 4.0 (Int)"):
            out["permissive_index_without_permissive_source_photo"]+=1
        valid,_,_,ids=projection(current,name,tid)
        if valid:
            out["strict_current_source_metadata"]+=1
            if oid not in bbox and oid not in gbif:
                out["strict_source_outside_bbox_and_gbif"]+=1
                new_ids.update(ids)
    out["strict_outside_bbox_and_gbif_photo_ids"]=len(new_ids)
    return {"counts":dict(out),"indexed_record_licenses":dict(licenses),
            "indexed_data_resources":dict(providers)}


def run(plan):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Frozen plan changed")
    results={}
    for name,(guid,fullname,tid,gtid) in TAXA.items():
        candidates=get(BIE,{"q":f'"{name}"',"pageSize":20})["searchResults"]
        if candidates["totalRecords"]!=1 or len(candidates["results"])!=1:
            raise ValueError("Ambiguous taxon")
        tax=candidates["results"][0]
        if (tax.get("guid")!=guid or tax.get("scientificName")!=fullname or
            tax.get("rank")!="species" or tax.get("taxonomicStatus")!="accepted"):
            raise ValueError("Taxonomy changed")
        a,fac,rows=indexed_media(f'taxonConceptID:"{guid}"',guid,fullname,"asc")
        b,fac2,rows2=indexed_media(f'scientificName:"{fullname}"',guid,fullname,"desc")
        if a!=b or fac!=fac2 or set(rows)!=set(rows2):
            raise ValueError("Independent exact query differs")
        profile=get(PROFILE+guid,{})
        representative=profile.get("imageIdentifier")
        profile_overlap=sum(bool(representative and (representative==r.get("image") or representative in (r.get("images") or []))) for r in rows.values())
        ids=sorted({oid for row in rows.values() if (oid:=origin_id(row)) is not None})
        source=source_lookup(ids)
        bbox=fetch(tid,BBOX)
        gbif=gbif_ids(gtid)
        results[name]={"index_total":a,"index_multimedia_facet":fac,
                       "exact_queries_match":True,"profile_representative_present":bool(representative),
                       "profile_representative_index_overlap":profile_overlap,
                       "profile_additional_image_count":len(profile.get("images") or []),
                       **aggregate(rows,source,bbox,gbif,name,tid)}
    return {"schema":"finder-acanthurus-br-sibbr-media-v1","plan_sha256":PLAN,
            "species":results,"photo_pixels_accessed":False,"model_eligible":False,
            "independence_certified":False,"scientific_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    args=p.parse_args()
    print(json.dumps(run(args.plan),indent=2,sort_keys=True,allow_nan=False))
