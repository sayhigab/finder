"""Bounded CPJUMP1 public listing experiment; never fetch image objects.

The plate is fixed by the published experiment metadata (lists one fewer nominal
site's worth of files); its sole acquisition prefix was confirmed by S3
delimiter listing. Save pages privately. Reproducibility is conditional on
the public bucket remaining unchanged.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

PLATE = "BR00116992"
ACQUISITION = PLATE + "__2020-11-05T21_31_31-Measurement1"
PREFIX = "cpg0000-jump-pilot/source_4/images/2020_11_04_CPJUMP1/images/" + ACQUISITION + "/Images/"
NS = {"s":"http://s3.amazonaws.com/doc/2006-03-01/"}
WELLS_SHA = "6b3e1e6e1296776bb812fff01d61fee90694d280bc4e5a96f549ff07f803280d"
PATTERN = re.compile(r"r(0[1-9]|1[0-6])c(0[1-9]|1[0-9]|2[0-4])f(0[1-9]|1[0-6])p01-ch([1-8])sk1fk1fl1\.tiff")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def objects(directory, fetch=False):
    directory.mkdir(parents=True,exist_ok=True)
    seen = set()
    token = None
    result = []
    page_hashes = []
    for page in range(40):
        path=directory/f"page-{page:02d}.xml"
        if fetch:
            query={"list-type":"2","prefix":PREFIX,"max-keys":"1000"}
            if token: query["continuation-token"]=token
            url="https://cellpainting-gallery.s3.amazonaws.com/?"+urllib.parse.urlencode(query)
            with urllib.request.urlopen(url,timeout=30) as response:
                raw=response.read(2_000_001)
            if len(raw)>2_000_000: raise ValueError("Listing page exceeds bound")
            path.write_bytes(raw)
        with path.open("rb") as handle: raw=handle.read(2_000_001)
        if len(raw)>2_000_000: raise ValueError("Listing page exceeds bound")
        page_hashes.append(hashlib.sha256(raw).hexdigest())
        root=ET.fromstring(raw)
        if root.findtext("s:Prefix",namespaces=NS)!=PREFIX:
            raise ValueError("Wrong acquisition prefix")
        if page and root.findtext("s:ContinuationToken",namespaces=NS)!=token:
            raise ValueError("Listing token chain mismatch")
        entries=root.findall("s:Contents",NS)
        if int(root.findtext("s:KeyCount",namespaces=NS))!=len(entries):
            raise ValueError("Listing count mismatch")
        for entry in entries:
            key=entry.findtext("s:Key",namespaces=NS)
            size=int(entry.findtext("s:Size",namespaces=NS))
            if not key.startswith(PREFIX) or key in seen or size<0:
                raise ValueError("Invalid listing key or duplicate")
            seen.add(key)
            result.append((key,size))
        last=root.findtext("s:IsTruncated",namespaces=NS)
        if last=="false": return sorted(result),page_hashes
        token=root.findtext("s:NextContinuationToken",namespaces=NS)
        if last!="true" or not token: raise ValueError("Incomplete listing")
    raise ValueError("Page limit exceeded")


def write_csv(path,header,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def prepare(directory,wells,output):
    listing,pages=objects(directory)
    if digest(wells)!=WELLS_SHA: raise ValueError("Repeat the pinned well-metadata conversion first")
    with wells.open(encoding="utf-8",newline="") as f:
        plan=sorted((r["plate_id"],r["well_id"],r["split"]) for r in csv.DictReader(f) if r["plate_id"]==PLATE)
    if len(plan)!=384 or any(s!="validation" for p,w,s in plan):
        raise ValueError("Unexpected fixed well cohort")
    rows=[]
    nonimage=0
    for key,size in listing:
        filename=key.removeprefix(PREFIX)
        if filename=="Index.idx.xml":
            nonimage+=1
            continue
        m=PATTERN.fullmatch(filename)
        if not m or size==0:
            raise ValueError("Unrecognized listing entry")
        r,c,site,ch=m.groups()
        rows.append((ACQUISITION,PLATE,chr(64+int(r))+c,site,ch,key))
    output.mkdir(parents=True,exist_ok=False)
    write_csv(output/"wells.csv",("plate_id","well_id","split"),plan)
    write_csv(output/"inventory.csv",("acquisition_id","plate_id","well_id","site_id","channel_id","file_reference"),rows)
    write_csv(output/"channels.csv",("channel_id",),[(str(i),) for i in range(1,9)])
    # Independent SQL grouping from the raw keys uses fixed-width extraction,
    # not the canonical converter's regex or Finder's counting implementation.
    db=sqlite3.connect(":memory:")
    db.execute("create table file(name text primary key,bytes integer)")
    db.executemany("insert into file values (?,?)",[(key[len(PREFIX):],size) for key,size in listing if key!=PREFIX+"Index.idx.xml"])
    db.execute("create view fields as select substr(name,2,2)||substr(name,5,2) as well, substr(name,8,2) as site,substr(name,16,1) as ch from file")
    independent=db.execute("select count(*), count(distinct well), count(distinct well||site) from fields").fetchone()
    slot_summary=db.execute("select count(*), min(n), max(n), min(d), max(d) from (select count(*) n,count(distinct ch) d from fields group by well,site)").fetchone()
    histogram=db.execute("select n, count(*) from (select count(distinct site) n from fields group by well) group by n order by n").fetchall()
    channel_hist=db.execute("select ch,count(*) from fields group by ch order by ch").fetchall()
    return {"listing_pages":len(pages),"listing_object_count":len(listing),"non_image_index_files":nonimage,
                      "canonical_hashes":{p.name:digest(p) for p in output.glob("*.csv")},
                      "sorted_listing_sha256":hashlib.sha256(json.dumps(listing,separators=(",",":")).encode()).hexdigest(),
                      "sql_rows_wells_sites":independent,"sql_site_count_min_max_rows_min_max_channels":slot_summary,
                      "sql_sites_per_well":histogram,"sql_channels":channel_hist}


def main():
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest="command",required=True)
    for command in ("list","prepare","verify"):
        s=sub.add_parser(command)
        s.add_argument("--listing",required=True,type=Path)
        if command in ("prepare","verify"):
            s.add_argument("--wells",required=True,type=Path)
            s.add_argument("--output",required=True,type=Path)
        if command=="verify": s.add_argument("--report",required=True,type=Path)
    args=p.parse_args()
    if args.command=="list":
        result,pages=objects(args.listing,fetch=True)
        print(f"Saved {len(pages)} listing pages, {len(result)} objects; no image bytes")
    else:
        result=prepare(args.listing,args.wells,args.output)
        if args.command=="verify":
            reported=json.loads(args.report.read_text(encoding="utf-8"))
            rows,wells,sites=result["sql_rows_wells_sites"]
            _,minrows,maxrows,minchannels,maxchannels=result["sql_site_count_min_max_rows_min_max_channels"]
            assert minrows==maxrows==minchannels==maxchannels==8
            assert all(ch==str(i) and n==sites for i,(ch,n) in enumerate(result["sql_channels"],1))
            expected={"inventory_rows":rows,"well_records":wells,"observed_sites":sites,
                      "complete_observed_sites":sites,"wells_with_inventory":wells,
                      "wells_without_inventory":0,"missing_expected_channel_slots":0,
                      "duplicate_channel_slot_rows":0,"unexpected_channel_rows":0,
                      "reused_file_references":0,"unbound_inventory_rows":0}
            for key,value in expected.items():
                assert reported["counts"][key]==value,key
                assert reported["split_plan"]["split_summary"]["validation"].get(key,value)==value,key
            assert reported["observed_sites_per_acquisition_well_histogram"]==[
                {"observed_sites":n,"acquisition_well_pairs":count} for n,count in result["sql_sites_per_well"]]
            assert reported["source_sha256"]=={
                k:result["canonical_hashes"][f] for k,f in (("metadata","wells.csv"),("inventory","inventory.csv"),("channels","channels.csv"))}
            result["reference_agrees"]=True
        print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
