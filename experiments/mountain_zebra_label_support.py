"""Pinned metadata-only replication of the future-window label-support protocol."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import zipfile

import numpy as np

from finder_audit.event_chronology import audit_event_chronology
from finder_audit.event_temporal import FIELDS, THRESHOLDS
from karoo_temporal import naive_seconds

ARCHIVE_SHA = "79cd1bb5aff15b01a4c6ee118a595a5e23022ab00093adcde45423789a751ced"
METADATA_SHA = "07c684418a33de3cba145b963746fdedfa59007969f158fac2861b8ad9c09212"
MEMBER = "SnapshotMountainZebra_S1_v1.0.json"


def unique(records):
    table = {}
    for record in records:
        key = record["id"]
        if key is None or key == "" or key in table:
            raise ValueError("Missing or duplicate source identifier")
        table[key] = record
    return table


def load_source(archive):
    if archive.stat().st_size > 20_000_000 or hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA:
        raise ValueError("Source archive differs")
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != [MEMBER] or z.getinfo(MEMBER).file_size > 64*1024**2:
            raise ValueError("Unexpected archive")
        raw = z.read(MEMBER)
    if hashlib.sha256(raw).hexdigest() != METADATA_SHA:
        raise ValueError("Source metadata differs")
    source = json.loads(raw)
    images, annotations, categories = (unique(source[k]) for k in ("images","annotations","categories"))
    if tuple(map(len,(images,annotations,categories))) != (73570,73606,54):
        raise ValueError("Unexpected source record counts")
    events = defaultdict(list)
    for frame in images.values():
        event = frame["seq_id"]
        if not isinstance(event,str) or not event or not frame["location"]:
            raise ValueError("Missing membership")
        events[event].append(frame)
    ann = defaultdict(list)
    for a in annotations.values():
        if a["image_id"] not in images or a["category_id"] not in categories:
            raise ValueError("Dangling source annotation")
        if "seq_id" in a and a["seq_id"] != images[a["image_id"]]["seq_id"]:
            raise ValueError("Conflicting source membership")
        ann[a["image_id"]].append(a["category_id"])
    return events,ann,categories


def prepare_plan(events, output):
    domains = defaultdict(list)
    times = {}
    quality = Counter()
    for event, frames in events.items():
        locations = {f["location"] for f in frames}
        if len(locations)!=1:
            raise ValueError("Ambiguous location membership")
        group = next(iter(locations))
        times[event]=(group,"","","")
        if any(type(r["frame_num"]) is not int or type(r["seq_num_frames"]) is not int for r in frames):
            quality["non_integer_positions"]+=1
            continue
        ordered=sorted(frames,key=lambda f:f["frame_num"])
        if {f["seq_num_frames"] for f in frames}!={len(frames)}:
            quality["inconsistent_declared_size"]+=1
            continue
        if [f["frame_num"] for f in ordered]!=list(range(1,len(frames)+1)):
            quality["incomplete_positions"]+=1
            continue
        try:
            seconds=[naive_seconds(f.get("datetime")) for f in ordered]
        except ValueError:
            quality["missing_or_invalid_recorded_time"]+=1
            continue
        if any(a>b for a,b in zip(seconds,seconds[1:])):
            quality["decreasing_recorded_time"]+=1
            continue
        quality["valid_recorded_time"]+=1
        times[event]=(group,"recorded-naive-within-location",str(seconds[0]),str(seconds[-1]))
        domains[group].append((seconds[0],event))
    splits={event:"validation" for event in events}
    eligible=0
    for domain,entries in domains.items():
        if len(entries)<5:
            continue
        eligible+=1
        cutoff=sorted(start for start,_ in entries)[-((len(entries)+4)//5)]
        for start,event in entries:
            splits[event]="test" if start>=cutoff else "train"
    output.mkdir(parents=True,exist_ok=False)
    plan=output/"fixed-window.csv"
    with plan.open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(FIELDS)
        for event in sorted(events):
            group,clock,start,end=times[event]
            w.writerow((event,group,splits[event],clock,start,end))
    aggregate={"source_archive_sha256":ARCHIVE_SHA,"source_metadata_sha256":METADATA_SHA,
               "source_images":sum(map(len,events.values())),"source_annotations":73606,
               "source_groups":len({v[0] for v in times.values()}),"source_events":len(events),
               "source_empty_datetime_images":sum(r.get("datetime")=="" for frames in events.values() for r in frames),
               "clock_quality":dict(quality),"eligible_domains":eligible,
               "split":dict(Counter(splits.values())),"plan_sha256":hashlib.sha256(plan.read_bytes()).hexdigest()}
    (output/"preflight.json").write_text(json.dumps(aggregate,indent=2)+"\n",encoding="utf-8")
    return aggregate


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    a=parser.parse_args()
    events,_,_=load_source(a.archive)
    print(json.dumps(prepare_plan(events,a.output),indent=2))
