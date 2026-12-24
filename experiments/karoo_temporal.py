"""Reproduce recorded-clock temporal proximity without opening any photographs."""
import argparse
from collections import Counter,defaultdict
import csv
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import zipfile

import numpy as np
from finder_audit.provenance import stable_digest
from karoo_sequence import ARCHIVE_SHA,METADATA_SHA,MEMBER
from karoo_event_selection import select

SELECTION_SHA="50fae7a77f02f8a0480312cced25461c449cc4fe10479dc91fc41afeaa93c554"
EPOCH=datetime(1970,1,1)
TIME=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}")
FIELDS=("event_id","group","split","clock_id","start_seconds","end_seconds")
THRESHOLDS=(0,60,600,3600,86400)
PAIRS=(("train","validation"),("train","test"),("validation","test"))


def naive_seconds(value):
    if not isinstance(value,str) or not TIME.fullmatch(value):raise ValueError("Unknown recorded time")
    moment=datetime.strptime(value,"%Y-%m-%d %H:%M:%S")
    delta=moment-EPOCH
    seconds=delta.days*86400+delta.seconds
    if seconds<0:raise ValueError("Pre-epoch recorded time")
    return seconds


def prepare(archive,directory):
    if hashlib.sha256(archive.read_bytes()).hexdigest()!=ARCHIVE_SHA:raise ValueError("Source archive differs")
    with zipfile.ZipFile(archive) as z:
        if z.namelist()!=[MEMBER] or z.getinfo(MEMBER).file_size>64*1024**2:raise ValueError("Unexpected archive")
        raw=z.read(MEMBER)
    if hashlib.sha256(raw).hexdigest()!=METADATA_SHA:raise ValueError("Source metadata differs")
    data=json.loads(raw)
    groups=defaultdict(list)
    for r in data["images"]:groups[r["seq_id"]].append(r)
    if len(groups)!=14889:raise ValueError("Source event count differs")
    times={};quality=Counter()
    for event,rows in groups.items():
        locations={r["location"] for r in rows}
        if len(locations)!=1 or not next(iter(locations)):raise ValueError("Unclear event grouping")
        sorted_rows=sorted(rows,key=lambda r:r["frame_num"])
        if ([r["frame_num"] for r in sorted_rows]!=list(range(1,len(rows)+1)) or
            any(r["seq_num_frames"]!=len(rows) for r in rows)):
            raise ValueError("Incomplete event membership")
        location=next(iter(locations))
        try:
            seconds=[naive_seconds(r.get("datetime")) for r in sorted_rows]
        except ValueError:
            quality["invalid_or_missing_time_events"]+=1
            times[event]=(location,"","","")
            continue
        if any(a>b for a,b in zip(seconds,seconds[1:])):
            quality["decreasing_time_events"]+=1
            times[event]=(location,"","","")
            continue
        quality["valid_time_events"]+=1
        times[event]=(location,"recorded-naive-within-location",str(seconds[0]),str(seconds[-1]))
    selected=select(archive)
    if stable_digest(selected)!=SELECTION_SHA:raise ValueError("Locked cohort differs")
    assignments={"locked":{e["event"]:"train" if e["split"]=="train" else "test" for e in selected}}
    for mode in ("sequence","location"):
        keys=set(times) if mode=="sequence" else {r[0] for r in times.values()}
        ordered=sorted(keys,key=lambda k:(hashlib.sha256(f"42:{mode}:{k}".encode()).hexdigest(),k))
        n=len(ordered);train=3*n//5;val=n//5
        splits={key:"train" if i<train else "validation" if i<train+val else "test" for i,key in enumerate(ordered)}
        assignments[mode]={event:splits[event if mode=="sequence" else v[0]] for event,v in times.items()}
    directory.mkdir(parents=True,exist_ok=False)
    for name,assignment in assignments.items():
        with (directory/f"{name}.csv").open("x",newline="",encoding="utf-8") as f:
            w=csv.writer(f);w.writerow(FIELDS)
            for event,split in sorted(assignment.items()):
                group,clock,start,end=times[event]
                w.writerow((event,group,split,clock,start,end))
    print(json.dumps({"timestamp_quality":dict(quality),"source_event_count":len(times),
                     "assignments":{name:dict(Counter(a.values())) for name,a in assignments.items()}},indent=2))


def verify(path,report_path):
    report=json.loads(report_path.read_text())
    with path.open(newline="",encoding="utf-8") as f:rows=list(csv.DictReader(f))
    assert report["source_sha256"]["metadata"]==hashlib.sha256(path.read_bytes()).hexdigest()
    by=defaultdict(lambda:defaultdict(list))
    all_groups=defaultdict(Counter)
    all_clocks=defaultdict(set)
    known=Counter();unknown=Counter()
    for r in rows:
        group,clock,split=r["group"],r["clock_id"],r["split"]
        all_groups[group][split]+=1
        if clock:
            by[group,clock][split].append((int(r["start_seconds"]),int(r["end_seconds"])))
            all_clocks[group].add(clock);known[split]+=1
        else:unknown[split]+=1
    assert report["counts"]=={"event_records":len(rows),"camera_groups":len(all_groups),
        "clock_domains":len(by),"events_with_declared_clock":sum(known.values()),
        "events_without_declared_clock":sum(unknown.values()),
        "groups_with_multiple_clock_domains":sum(len(v)>1 for v in all_clocks.values()),
        "cross_split_groups":sum(len(v)>1 for v in all_groups.values())}
    for s in ("train","validation","test"):
        assert report["split_plan"]["split_summary"][s]=={"event_records":known[s]+unknown[s],
            "events_with_declared_clock":known[s],"events_without_declared_clock":unknown[s],
            "camera_groups":sum(s in v for v in all_groups.values())}
    comparisons=0
    for first,second in PAIRS:
        measured=report["temporal_pairs"][first+"_"+second]
        same=sum(g[first]*g[second] for g in all_groups.values())
        assert measured["same_group_pairs"]==same
        assert measured["shared_groups"]==sum(first in g and second in g for g in all_groups.values())
        pair_totals=np.zeros(len(THRESHOLDS),dtype=np.int64)
        first_matches=np.zeros(len(THRESHOLDS),dtype=np.int64)
        second_matches=np.zeros(len(THRESHOLDS),dtype=np.int64)
        groups_near=[set() for _ in THRESHOLDS]
        comparable=0;domains=0;comparable_groups=set();support_a=support_b=0
        for (group,clock),splits in by.items():
            a=np.asarray(splits.get(first,[]),dtype=np.int64)
            b=np.asarray(splits.get(second,[]),dtype=np.int64)
            if not len(a) or not len(b):continue
            comparable+=len(a)*len(b);domains+=1;comparable_groups.add(group)
            support_a+=len(a);support_b+=len(b)
            seen_b=np.zeros((len(THRESHOLDS),len(b)),dtype=bool)
            for offset in range(0,len(a),128):
                block=a[offset:offset+128]
                # Independent explicit integer gap computation, no bisection.
                gaps=np.maximum(0,np.maximum(block[:,0,None]-b[None,:,1],b[None,:,0]-block[:,1,None]))
                comparisons+=gaps.size
                for i,t in enumerate(THRESHOLDS):
                    matches=gaps<=t
                    n=int(matches.sum());pair_totals[i]+=n
                    first_matches[i]+=int(matches.any(axis=1).sum())
                    seen_b[i]|=matches.any(axis=0)
                    if n:groups_near[i].add(group)
            second_matches+=seen_b.sum(axis=1)
        assert measured["comparable_pairs"]==comparable
        assert measured["uncomparable_same_group_pairs"]==same-comparable
        assert measured["comparable_groups"]==len(comparable_groups)
        assert measured["comparable_clock_domains"]==domains
        assert measured["first_events_with_comparable"]==support_a
        assert measured["second_events_with_comparable"]==support_b
        for i,t in enumerate(THRESHOLDS):
            assert measured["thresholds"][i]=={"threshold_seconds":t,"pairs_within_threshold":int(pair_totals[i]),
                "first_events_within_threshold":int(first_matches[i]),"second_events_within_threshold":int(second_matches[i]),
                "groups_within_threshold":len(groups_near[i])}
    print(json.dumps({"event_records":len(rows),"independent_pair_distances":comparisons,
                      "aggregate_sha256":hashlib.sha256(report_path.read_bytes()).hexdigest(),"reference_agrees":True}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="stage",required=True)
    s=sub.add_parser("prepare");s.add_argument("--archive",required=True,type=Path);s.add_argument("--directory",required=True,type=Path)
    s=sub.add_parser("verify");s.add_argument("--metadata",required=True,type=Path);s.add_argument("--report",required=True,type=Path)
    a=p.parse_args()
    if a.stage=="prepare":prepare(a.archive,a.directory)
    else:verify(a.metadata,a.report)
