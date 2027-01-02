"""Audit original NMNH fish catalog media, using publicly exposed search metadata."""
import argparse
from collections import Counter
import hashlib
import http.cookiejar
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request

PLAN="818cca387cf67014b44e382961decc68e2d111418228d3188bd1ee2c07e88d6a"
BASE="https://collections.nmnh.si.edu/search/fishes/"
TAXA=("bahianus","chirurgus","coeruleus")
HEADERS={"User-Agent":"Mozilla/5.0","Referer":BASE,"X-Requested-With":"XMLHttpRequest"}
MAX_RECORDS=500


def fetch(epithet,images=False,alternate=False):
    if epithet not in TAXA or (images and alternate):
        raise ValueError("Unplanned query")
    op=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    query=("?qn=acanthurus+" if alternate else "?q=qn+acanthurus+")+epithet+("+io+1" if images else "")
    with op.open(urllib.request.Request(BASE+query,headers=HEADERS),timeout=35) as r:
        if r.status!=200:
            raise ValueError("Catalog initialization failed")
        r.read(1_000_001)
    terms=("qn " if alternate else "q |ideqn| ")+"acanthurus "+epithet+(" |issoi| 1" if images else "")
    rows={}
    expected=None
    while expected is None or len(rows)<expected:
        params={"action":1 if not rows else 3,"qtype":12,"view":"keyword:grid",
                "start":len(rows),"limit":100,"terms":terms,"cart":"false","dir":"ASC",
                "sort":"catnb.catnc" if alternate else "idefa.ideqn"}
        req=urllib.request.Request(BASE+"search.php",data=urllib.parse.urlencode(params).encode(),headers=HEADERS)
        with op.open(req,timeout=40) as r:
            raw=r.read(20_000_001)
        if len(raw)>20_000_000:
            raise ValueError("Catalog response exceeds budget")
        d=json.loads(raw)
        n=d.get("totalRecords");page=d.get("records")
        if (type(n) is not int or not 0<=n<=MAX_RECORDS or
            expected is not None and expected!=n or d.get("recordStart")!=len(rows) or
            not isinstance(page,list) or len(page)!=min(100,n-len(rows))):
            raise ValueError(f"Unstable or incomplete catalog pagination for {epithet}, images={images}, alternate={alternate}, expected={expected}, total={n}, offset={len(rows)}, returned_start={d.get('recordStart')}, page_count={len(page) if isinstance(page,list) else None}")
        expected=n
        for row in page:
            key=row.get("_id")
            if type(key) is not int or key in rows:
                raise ValueError("Missing or duplicate record")
            rows[key]=row
    return rows


def country(row):
    value=(row.get("darct") or "").strip().casefold()
    if value in {"brazil","brasil"}:
        return "explicit_brazil"
    if value:
        return "other_country"
    return "country_missing"


def modality(media):
    title=media.get("multt") or ""
    desc=media.get("mulds") or ""
    if re.search(r"field notes?",title,re.I):
        return "field_note"
    if re.search(r"\bRAD\d+|radiograph",title+" "+desc,re.I):
        return "radiograph_metadata"
    if re.search(r"photograph lateral view",title,re.I):
        return "lateral_photo_metadata"
    if re.search(r"slide\s*35\s*mm",title,re.I):
        return "slide_metadata"
    return "undetermined"


def rights(media):
    return (media.get("detrs") or "not_supplied").strip()


def media_projection(rows):
    assets={}
    linked=Counter()
    for row in rows.values():
        for m in row.get("mulmm") or []:
            ident=m.get("mulid")
            if type(ident) is not int:
                raise ValueError("Missing individual media ID")
            mode=modality(m);lic=rights(m)
            linked[(mode,lic)]+=1
            assets.setdefault(ident,set()).add((mode,lic))
    if any(len(v)!=1 for v in assets.values()):
        raise ValueError("Shared media metadata conflict")
    unique=Counter(next(iter(v)) for v in assets.values())
    return assets,linked,unique


def flat(counts):
    return {f"{m}|{r}":n for (m,r),n in sorted(counts.items())}


def aggregate(epithet,allrows,filtered,alternate):
    name="Acanthurus "+epithet
    if set(allrows)!=set(alternate) or not set(filtered)<=set(allrows):
        raise ValueError("Independent queries disagree or media set not subset")
    for key,row in allrows.items():
        # The portal's two views should agree on nominal taxon and source country.
        if (row.get("idefa",{}).get("ideqn"),row.get("darct")) != (
                alternate[key].get("idefa",{}).get("ideqn"),alternate[key].get("darct")):
            raise ValueError("Catalog projection differs between exact queries")
    nominal=Counter()
    countries=Counter()
    br={}
    for key,row in allrows.items():
        tax=row.get("idefa",{}).get("ideqn")
        if tax!=name:
            nominal["not_literal_target"]+=1
        else:
            nominal["literal_target"]+=1
            countries[country(row)]+=1
            if country(row)=="explicit_brazil":
                br[key]=row
    for key,row in filtered.items():
        if not row.get("mulmm"):
            raise ValueError("Image-filtered record has no linked media metadata")
        if not {m.get("mulid") for m in row["mulmm"]} <= {m.get("mulid") for m in allrows[key].get("mulmm") or []}:
            raise ValueError("Media-filter result differs from unfiltered metadata")
    assets,links,unique=media_projection(filtered)
    excluded={k:r for k,r in allrows.items() if k not in filtered and r.get("mulmm")}
    ex_assets,ex_links,ex_unique=media_projection(excluded)
    result={
        "all_records":len(allrows),"independent_query_records":len(alternate),
        "independent_queries_match":True,"nominal_counts":dict(nominal),
        "literal_target_country_counts":dict(countries),"image_filter_records":len(filtered),
        "image_filter_literal_target_records":sum(r.get("idefa",{}).get("ideqn")==name for r in filtered.values()),
        "image_filter_country_counts":dict(Counter(country(r) for r in filtered.values())),
        "image_filter_record_media_links":sum(links.values()),
        "image_filter_unique_media":len(assets),
        "image_filter_link_metadata":flat(links),"image_filter_unique_metadata":flat(unique),
        "outside_filter_records_with_media":len(excluded),
        "outside_filter_media_links":sum(ex_links.values()),
        "outside_filter_unique_media":len(ex_assets),"outside_filter_link_metadata":flat(ex_links),
        "literal_brazil_records_with_any_media":sum(bool(r.get("mulmm")) for r in br.values()),
        "literal_brazil_media_links":sum(len(r.get("mulmm") or []) for r in br.values()),
        "literal_brazil_records_in_image_filter":len(set(br)&set(filtered)),
        "country_missing_image_filter_records":sum(country(r)=="country_missing" for r in filtered.values()),
    }
    return result,assets


def fetch_with_retry(epithet,images=False,alternate=False):
    try:
        return fetch(epithet,images,alternate)
    except ValueError as error:
        if not str(error).startswith("Unstable or incomplete catalog pagination"):
            raise
        time.sleep(2)
        return fetch(epithet,images,alternate)


def run(plan):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Frozen plan changed")
    results={}
    global_assets={}
    for s in TAXA: # deliberately serialized sessions; the service retains search state
        allrows=fetch_with_retry(s)
        filt=fetch_with_retry(s,images=True)
        alt=fetch_with_retry(s,alternate=True)
        results[s],assets=aggregate(s,allrows,filt,alt)
        for ident in assets:
            global_assets.setdefault(ident,set()).add(s)
    return {"schema":"finder-acanthurus-nmnh-direct-media-v1","plan_sha256":PLAN,
            "species":results,"global_image_filter_unique_media":len(global_assets),
            "cross_species_shared_media":sum(len(v)>1 for v in global_assets.values()),
            "photo_pixels_accessed":False,"model_eligible":False,"independence_certified":False,
            "scientific_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);a=p.parse_args()
    print(json.dumps(run(a.plan),indent=2,sort_keys=True,allow_nan=False))
