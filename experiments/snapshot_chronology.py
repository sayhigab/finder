"""Prepare pinned metadata-only fixed future-window Snapshot Safari challenges."""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path
import zipfile

import numpy as np

from finder_audit.event_temporal import FIELDS, THRESHOLDS
from karoo_temporal import naive_seconds

SOURCES={
    "camdeboo":("76028ae41aeb7bbc186031d427bf355a4a5e9016a2616d0ed54223efb26604bc",
        "a94e819183ba725864ffb6d215bb9547c0464618135e2215af7e38e36f7a6f91",
        "SnapshotCamdeboo_S1_v1.0.json",12132,30551,30717,1),
    "kgalagadi":("eccad79e09a6afa6e083b7d15a051f5b6443263ca894bf0882fb8691b8877dee",
        "16e013fef2e45a6504b8a0d2e3b681a136a11d4737a129b277929e44c0f4966d",
        "SnapshotKgalagai_S1_v1.0.json",3611,10357,10402,0),
}


def prepare(archive,directory,source):
    archive_sha,metadata_sha,member,event_count,image_count,annotation_count,incomplete_count=SOURCES[source]
    if archive.stat().st_size>20_000_000 or hashlib.sha256(archive.read_bytes()).hexdigest()!=archive_sha:
        raise ValueError("Source archive differs")
    with zipfile.ZipFile(archive) as z:
        if z.namelist()!=[member] or z.getinfo(member).file_size>64*1024**2:
            raise ValueError("Unexpected archive")
        raw=z.read(member)
    if hashlib.sha256(raw).hexdigest()!=metadata_sha:
        raise ValueError("Source metadata differs")
    d=json.loads(raw)
    grouped=defaultdict(list)
    ids=set()
    for r in d["images"]:
        if r["id"] in ids or not r["seq_id"] or not r["location"]:
            raise ValueError("Missing membership or duplicate image ID")
        ids.add(r["id"])
        grouped[r["seq_id"]].append(r)
    if len(grouped)!=event_count or len(ids)!=image_count or len(d["annotations"])!=annotation_count:
        raise ValueError("Unexpected source counts")
    times={}
    domains=defaultdict(list)
    quality=Counter()
    for event,rows in grouped.items():
        loc={r["location"] for r in rows}
        frames=sorted(rows,key=lambda r:r["frame_num"])
        if len(loc)!=1:
            raise ValueError("Ambiguous location membership")
        group=next(iter(loc))
        positions=[r["frame_num"] for r in frames]
        declared={r["seq_num_frames"] for r in rows}
        if positions!=list(range(1,len(rows)+1)) or declared!={len(rows)}:
            # Preflight amendment: exact known incomplete shape only. No
            # bounds are inferred from incomplete frames.
            if source!="camdeboo" or positions!=[1,3] or declared!={3}:
                raise ValueError("Unexpected structural ambiguity")
            quality["incomplete_sequence_events"]+=1
            times[event]=(group,"","","")
            continue
        try:
            seconds=[naive_seconds(r.get("datetime")) for r in frames]
        except ValueError:
            quality["invalid_or_missing_time_events"]+=1
            times[event]=(group,"","","")
            continue
        if any(a>b for a,b in zip(seconds,seconds[1:])):
            quality["decreasing_time_events"]+=1
            times[event]=(group,"","","")
            continue
        quality["valid_time_events"]+=1
        times[event]=(group,"recorded-naive-within-location",str(seconds[0]),str(seconds[-1]))
        domains[group].append((seconds[0],event))
    if quality["incomplete_sequence_events"]!=incomplete_count:
        raise ValueError("Incomplete source event count differs")
    split={event:"validation" for event in times}
    eligible_domains=0
    for group,events in domains.items():
        if len(events)<5:
            quality["valid_events_in_small_domains"]+=len(events)
            continue
        eligible_domains+=1
        count=(len(events)+4)//5
        cutoff=sorted(start for start,_ in events)[-count]
        for start,event in events:
            split[event]="test" if start>=cutoff else "train"
    directory.mkdir(parents=True,exist_ok=False)
    path=directory/"fixed-window.csv"
    with path.open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(FIELDS)
        for event in sorted(times):
            group,clock,start,end=times[event]
            w.writerow((event,group,split[event],clock,start,end))
    aggregate={"source":source,"source_archive_sha256":archive_sha,"source_metadata_sha256":metadata_sha,
        "source_image_records":len(ids),"source_annotations":len(d["annotations"]),
        "source_events":len(times),"source_groups":len({v[0] for v in times.values()}),
        "empty_datetime_image_records":sum(r.get("datetime")=="" for r in d["images"]),
        "timestamp_quality":dict(quality),"eligible_domains":eligible_domains,
        "assignment":dict(Counter(split.values())),"plan_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    (directory/"preflight.json").write_text(json.dumps(aggregate,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(aggregate,indent=2))


def verify(metadata,report_path,output):
    with metadata.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    report=json.loads(report_path.read_text())
    assert report["source_sha256"]["metadata"]==hashlib.sha256(metadata.read_bytes()).hexdigest()
    assert [r["gap_seconds"] for r in report["gap_summary"]]==list(THRESHOLDS)
    known=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r["clock_id"]:
            known[r["group"],r["clock_id"]][r["split"]].append((int(r["start_seconds"]),int(r["end_seconds"])))
    train=sum(r["split"]=="train" for r in rows)
    test=sum(r["split"]=="test" for r in rows)
    validation=sum(r["split"]=="validation" for r in rows)
    expected=Counter(
        event_records=len(rows),groups=len({r["group"] for r in rows}),clock_domains=len(known),
        train_events=train,test_events=test,validation_events=validation,
        train_unknown_clock=sum(r["split"]=="train" and not r["clock_id"] for r in rows),
        test_unknown_clock=sum(r["split"]=="test" and not r["clock_id"] for r in rows),
        validation_unknown_clock=sum(r["split"]=="validation" and not r["clock_id"] for r in rows))
    checks=0
    strict_groups=set()
    results=[Counter() for _ in THRESHOLDS]
    groups=[set() for _ in THRESHOLDS]
    # Independent broadcast comparisons against every test interval; no
    # earliest-boundary reduction. Block sizes bound peak memory.
    for (group,clock),s in known.items():
        a=np.asarray(s.get("train",[]),dtype=np.int64).reshape(-1,2)
        b=np.asarray(s.get("test",[]),dtype=np.int64).reshape(-1,2)
        if not len(b):
            expected["train_without_comparable_test"]+=len(a)
            continue
        expected["test_clock_domains"]+=1
        if not len(a):
            expected["test_without_comparable_train"]+=len(b)
            continue
        expected["test_domains_with_comparable_train"]+=1
        before=Counter()
        for start in range(0,len(a),128):
            block=a[start:start+128]
            # These pinned source seconds are safely inside int64 bounds.
            margin=b[None,:,0]-block[:,None,1]
            later=(block[:,None,0]>=b[None,:,0]).any(axis=1)
            strict=(margin>0).all(axis=1)
            expected["train_later_or_at_cutoff"]+=int(later.sum())
            expected["train_straddle_or_touch"]+=int((~later & ~strict).sum())
            expected["train_strictly_before"]+=int(strict.sum())
            checks+=margin.size
            for gap in THRESHOLDS:
                before[gap]+=int((margin>gap).all(axis=1).sum())
        if before[0]:
            expected["test_domains_with_strict_train"]+=1
            expected["test_events_with_strict_train"]+=len(b)
            strict_groups.add(group)
        for i,gap in enumerate(THRESHOLDS):
            if before[gap]:
                results[i]["retained_train_events"]+=before[gap]
                results[i]["test_events_with_retained_train"]+=len(b)
                results[i]["test_domains_with_retained_train"]+=1
                groups[i].add(group)
            if before[0] and not before[gap]:
                results[i]["test_domains_losing_strict_train"]+=1
    expected["test_groups_with_strict_train"]=len(strict_groups)
    assert all(expected[k]==v for k,v in report["counts"].items())
    for i,row in enumerate(report["gap_summary"]):
        assert row=={"gap_seconds":THRESHOLDS[i],"retained_train_events":results[i]["retained_train_events"],
            "strict_train_events_excluded_by_gap":expected["train_strictly_before"]-results[i]["retained_train_events"],
            "fixed_test_events":test,"test_events_with_retained_train":results[i]["test_events_with_retained_train"],
            "test_events_without_retained_train":test-results[i]["test_events_with_retained_train"],
            "test_domains_with_retained_train":results[i]["test_domains_with_retained_train"],
            "test_domains_losing_strict_train":results[i]["test_domains_losing_strict_train"],
            "test_groups_with_retained_train":len(groups[i])}
    result={"reference_pairwise_margins":checks,"reference_agrees":True,
        "preflight":json.loads((metadata.parent/"preflight.json").read_text()),"chronology":report}
    with output.open("x",encoding="utf-8") as f:
        f.write(json.dumps(result,indent=2)+"\n")
    print(json.dumps({"reference_pairwise_margins":checks,"reference_agrees":True}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="stage",required=True)
    s=sub.add_parser("prepare");s.add_argument("--source",choices=SOURCES,required=True);s.add_argument("--archive",type=Path,required=True);s.add_argument("--directory",type=Path,required=True)
    s=sub.add_parser("verify");s.add_argument("--metadata",type=Path,required=True);s.add_argument("--report",type=Path,required=True);s.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    if a.stage=="prepare":prepare(a.archive,a.directory,a.source)
    else:verify(a.metadata,a.report,a.output)
