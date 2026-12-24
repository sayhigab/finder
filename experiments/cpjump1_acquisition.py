"""Metadata-only order probe of two fixed CPJUMP1 plate cohorts.

Compound/24 h reproduces the trained pilot; CRISPR/96 h is an additional
metadata-only cohort. Separate cohort IDs are declared comparison groups
within one author batch, not assertions of uninterrupted instrument sessions.
Reads only bounded prefixes of public Harmony XML index metadata files.
"""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import urllib.request
import xml.etree.ElementTree as ET

from cpjump1_cellline import ROOT, BUCKET, list_objects
from cpjump1_sites import WELLS_SHA, write_csv
from cpjump1_wells import prepare

COHORTS=(("Compound","24"),("CRISPR","96"))
LABELS={"A549","U2OS"}
NS="{http://www.perkinelmer.com/PEHH/HarmonyV5}"
MAX_HEADER=65536
STAMP=re.compile(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})")
EPOCH=datetime(1970,1,1,tzinfo=timezone.utc)


def timestamp(text):
    m=STAMP.fullmatch(text)
    if not m: raise ValueError("Explicit offset timestamp required")
    if m[3]!="Z" and (int(m[3][1:3])>23 or int(m[3][4:])>59):
        raise ValueError("Invalid UTC offset")
    base=datetime.fromisoformat(m[1]+("+00:00" if m[3]=="Z" else m[3])).astimezone(timezone.utc)
    offset=base-EPOCH
    return Decimal(offset.days*86400+offset.seconds)+Decimal("0."+ (m[2] or "0"))


def metadata_header(plate,directory):
    prefix=ROOT+plate
    prefixes=list_objects(prefix,"/").findall("{*}CommonPrefixes/{*}Prefix")
    if len(prefixes)!=1: raise ValueError("Acquisition directory is not unique")
    key=prefixes[0].text+"Images/Index.idx.xml"
    url=BUCKET+key
    request=urllib.request.Request(url,headers={"Range":"bytes=0-65535"})
    with urllib.request.urlopen(request,timeout=60) as response:
        if response.status!=206 or response.geturl()!=url or not re.fullmatch(r"bytes 0-65535/[0-9]+",response.headers.get("Content-Range","")):
            raise ValueError("Server did not confirm requested metadata range")
        raw=response.read(MAX_HEADER+1)
    if len(raw)!=MAX_HEADER or b"<!DOCTYPE" in raw or b"<!ENTITY" in raw:
        raise ValueError("Unexpected metadata prefix")
    (directory/(plate+".xml")).write_bytes(raw)
    parser=ET.XMLPullParser(["end"])
    parser.feed(raw)
    fields=defaultdict(list)
    for event,element in parser.read_events():
        if element.tag in (NS+"PlateID",NS+"MeasurementID",NS+"MeasurementStartTime"):
            fields[element.tag.removeprefix(NS)].append(element.text)
    if set(fields)!={"PlateID","MeasurementID","MeasurementStartTime"} or any(len(v)!=1 for v in fields.values()):
        raise ValueError("Missing or ambiguous declared Harmony fields")
    if fields["PlateID"][0]!=plate: raise ValueError("XML plate ID differs from metadata")
    return {"plate":plate,"measurement_id":fields["MeasurementID"][0],"start":fields["MeasurementStartTime"][0],
            "header_sha256":hashlib.sha256(raw).hexdigest()}


def run(directory):
    wells=directory/"wells.csv"
    if not wells.exists(): prepare(directory/"source",wells)
    if hashlib.sha256(wells.read_bytes()).hexdigest()!=WELLS_SHA: raise ValueError("Pinned wells differ")
    groups=defaultdict(lambda:defaultdict(set))
    with wells.open(newline="",encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cohort=(r["modality"],r["timepoint"])
            if cohort in COHORTS and r["batch_status"]=="known" and r["batch_id"]=="2020_11_04_CPJUMP1":
                groups[cohort][r["cell_line"]].add(r["plate_id"])
    if set(groups)!=set(COHORTS) or any(set(g)!=LABELS or any(len(p)!=4 for p in g.values()) for g in groups.values()):
        raise ValueError("Fixed metadata cohort differs")
    plates=sorted({p for g in groups.values() for ids in g.values() for p in ids})
    if len(plates)!=16: raise ValueError("Expected distinct cohorts")
    headers=directory/"headers";headers.mkdir(exist_ok=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        info={r["plate"]:r for r in pool.map(lambda plate:metadata_header(plate,headers),plates)}
    rows=[]
    for cohort in COHORTS:
        group="-".join(cohort)
        selected=[]
        for label,p in sorted(groups[cohort].items()):
            for index,plate in enumerate(sorted(p)):
                r=info[plate]
                selected.append((timestamp(r["start"]), r["measurement_id"],plate,"train" if index<2 else "test",label))
        if len({r[0] for r in selected})!=8: raise ValueError("Tied source measurement start times")
        for order,(_,measurement,plate,split,label) in enumerate(sorted(selected)):
            rows.append((group,measurement,plate,str(order),split,label))
    write_csv(directory/"acquisitions.csv",("session_id","acquisition_id","plate_id","acquisition_order","split","label"),rows)
    (directory/"private-source.json").write_text(json.dumps(info,sort_keys=True,indent=2)+"\n")
    print("Read only",len(info)*MAX_HEADER,"metadata bytes; no image objects")
    # Independent direct pair comparison on exact timestamps; no Finder algorithm.
    expected={}
    for scope in ("all","train","validation","test"):
        group_labels=defaultdict(lambda:defaultdict(list))
        for group,measurement,plate,order,split,label in rows:
            if scope=="all" or split==scope:
                group_labels[group][label].append(timestamp(info[plate]["start"]))
        pairs=disjoint=transitions=adjacent=0
        all_disjoint=0
        for values in group_labels.values():
            series=sorted((t,label) for label,ts in values.items() for t in ts)
            adjacent+=len(series)-1
            transitions+=sum(a[1]!=b[1] for a,b in zip(series,series[1:]))
            if set(values)==LABELS:
                a,b=[values[label] for label in sorted(LABELS)]
                pairs+=1
                flag=all(x<y for x in a for y in b) or all(y<x for x in a for y in b)
                disjoint+=flag
                all_disjoint+=flag
        expected[scope]={"within_session_label_pairs":pairs,"disjoint_label_span_pairs":disjoint,
                         "multi_label_sessions_with_all_disjoint_spans":all_disjoint,
                         "consecutive_selected_pairs":adjacent,"consecutive_label_changes":transitions}
    (directory/"reference.json").write_text(json.dumps(expected,indent=2,sort_keys=True)+"\n")
    print(json.dumps(expected,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--report",type=Path,help="Verify an existing aggregate instead of fetching metadata")
    args=p.parse_args()
    if args.report is None:
        run(args.directory)
    else:
        expected=json.loads((args.directory/"reference.json").read_text())
        report=json.loads(args.report.read_text())
        if report["source_sha256"]["metadata"]!=hashlib.sha256((args.directory/"acquisitions.csv").read_bytes()).hexdigest():
            raise ValueError("Report source metadata differs")
        for scope,values in expected.items():
            for key,value in values.items():
                if report["order_diagnostics"][scope][key]!=value:
                    raise ValueError("Reference aggregate disagreement")
        print("Independent timestamp reference agrees in all four scopes.")
