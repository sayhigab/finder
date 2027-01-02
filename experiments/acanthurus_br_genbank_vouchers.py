"""Audit sequence source metadata for explicit Brazilian specimen links."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

PLAN="cae2c762d262911a9fc96b5e1ec3e345240674919c6d4aed4cc7c15c3d7acaa0"
BASE="https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
TAXA=["Acanthurus bahianus","Acanthurus chirurgus","Acanthurus coeruleus"]
LINK_KEYS=("specimen_voucher","culture_collection","bio_material")
REFSEQ=re.compile(r"reference sequence is identical to ([A-Z][A-Z0-9_]+)(?:\.\d+)?\.",re.I)


def get(path,params):
    url=BASE+path+"?"+urllib.parse.urlencode(params)
    req=urllib.request.Request(url,headers={"User-Agent":"Finder metadata audit"})
    with urllib.request.urlopen(req,timeout=45) as r:
        data=r.read(25_000_001)
    if len(data)>25_000_000:
        raise ValueError("Metadata response byte budget exceeded")
    return data


def search(name,brazil):
    q=f'"{name}"[Organism]'+(" AND Brazil[All Fields]" if brazil else "")
    d=json.loads(get("esearch.fcgi",{"db":"nuccore","term":q,"retmode":"json","retmax":500}))["esearchresult"]
    n=int(d["count"]);ids=d["idlist"]
    if n>500 or len(ids)!=n or len(set(ids))!=n:
        raise ValueError("Unstable, incomplete or out-of-budget sequence search")
    return ids


def extract(raw):
    rows=[]
    for seq in ET.fromstring(raw).findall("GBSeq"):
        sources=[f for f in seq.findall("GBSeq_feature-table/GBFeature")
                 if f.findtext("GBFeature_key")=="source"]
        if len(sources)!=1:
            raise ValueError("Missing or ambiguous source feature")
        qual={}
        for q in sources[0].findall("GBFeature_quals/GBQualifier"):
            k=q.findtext("GBQualifier_name")
            if not k:
                raise ValueError("Missing qualifier name")
            qual.setdefault(k,[]).append(q.findtext("GBQualifier_value",""))
        accession=seq.findtext("GBSeq_accession-version")
        if not accession:
            raise ValueError("Missing sequence accession")
        rows.append({"accession":accession,"organism":seq.findtext("GBSeq_organism"),
                     "qualifiers":qual,"comment":seq.findtext("GBSeq_comment",""),
                     "definition":seq.findtext("GBSeq_definition","")})
    return rows


def fetch(ids,source_slice=False):
    rows={}
    for i in range(0,len(ids),35):
        batch=ids[i:i+35]
        params={"db":"nuccore","id":",".join(batch),"rettype":"gb","retmode":"xml"}
        if source_slice:
            params.update(seq_start=1,seq_stop=1)
        page=extract(get("efetch.fcgi",params))
        if len(page)!=len(batch):
            raise ValueError("Incomplete sequence metadata batch")
        for row in page:
            acc=row["accession"]
            if acc in rows:
                raise ValueError("Duplicate sequence accession")
            rows[acc]=row
        time.sleep(.5)
    return rows


def origin(row,name):
    q=row["qualifiers"]
    if row["organism"]!=name or q.get("organism")!=[name]:
        return "taxon_mismatch"
    loc={v.split(":",1)[0].strip().casefold() for k in ("country","geo_loc_name") for v in q.get(k,[]) if v.strip()}
    if not loc:
        return "country_missing"
    if loc<= {"brazil","brasil"}:
        return "explicit_brazil"
    if loc & {"brazil","brasil"}:
        return "country_conflict"
    return "other_country"


def reference_aliases(rows):
    """Recognize only an explicitly documented RefSeq derivation."""
    by_base={k.split(".")[0]:k for k in rows}
    aliases={}
    for accession,row in rows.items():
        if not accession.startswith("NC_"):
            continue
        m=REFSEQ.search(row["comment"])
        if m and m.group(1) in by_base:
            original=by_base[m.group(1)]
            if original!=accession:
                aliases[accession]=original
    return aliases


def aggregate(name,limited,allrows):
    if not set(limited)<=set(allrows):
        raise ValueError("Limited query not contained in full query")
    countries=Counter(origin(r,name) for r in allrows.values())
    br={k:r for k,r in allrows.items() if origin(r,name)=="explicit_brazil"}
    lim_br={k for k,r in limited.items() if origin(r,name)=="explicit_brazil"}
    links=Counter()
    link_by_country=Counter()
    for r in allrows.values():
        q=r["qualifiers"]
        if any(any(v.strip() for v in q.get(k,[])) for k in LINK_KEYS) or any(v.upper().startswith("BOLD:") for v in q.get("db_xref",[])):
            link_by_country[origin(r,name)]+=1
    qualifier_counts=Counter()
    for row in br.values():
        q=row["qualifiers"]
        qualifier_counts.update(q.keys())
        for field in LINK_KEYS:
            if any(v.strip() for v in q.get(field,[])):
                links[field]+=1
        if any(v.upper().startswith("BOLD:") for v in q.get("db_xref",[])):
            links["bold_db_xref"]+=1
        if any(any(v.strip() for v in q.get(k,[])) for k in LINK_KEYS) or any(v.upper().startswith("BOLD:") for v in q.get("db_xref",[])):
            links["any_explicit_specimen_link"]+=1
    aliases=reference_aliases(br)
    return {"exact_taxon_query_records":len(allrows),"brazil_search_records":len(limited),
            "source_country_counts":dict(countries),"brazil_source_records":len(br),
            "brazil_source_records_recovered_outside_country_search":len(set(br)-lim_br),
            "brazil_source_qualifier_counts":dict(qualifier_counts),
            "brazil_explicit_link_counts":{k:links[k] for k in (*LINK_KEYS,"bold_db_xref","any_explicit_specimen_link")},
            "explicit_link_records_by_source_country":dict(link_by_country),
            "explicit_refseq_aliases":len(aliases),
            "brazil_records_after_explicit_refseq_dedup":len(br)-len(aliases),
            "specimen_independence_certified":False}


def run(plan):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN:
        raise ValueError("Frozen plan changed")
    out={}
    for name in TAXA:
        limited=fetch(search(name,True))
        allrows=fetch(search(name,False),source_slice=True)
        for k,r in limited.items():
            if k not in allrows or any(allrows[k][f]!=r[f] for f in ("qualifiers","comment","organism")):
                raise ValueError("Full record and slice source fields differ")
        out[name]={**aggregate(name,limited,allrows),"full_vs_slice_verified_limited_records":len(limited)}
    return {"schema":"finder-acanthurus-br-genbank-vouchers-v1","plan_sha256":PLAN,
            "species":out,"full_taxon_search_source_slice":[1,1],"raw_sequences_persisted":False,"photo_pixels_accessed":False,
            "model_eligible":False,"scientific_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path)
    a=p.parse_args()
    print(json.dumps(run(a.plan),indent=2,sort_keys=True,allow_nan=False))
