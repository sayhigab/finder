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
PLAN_SHA = "22e032b71b4c5fe6da0eb4c5838fcf5f367b7bd65bc4adf8b8846c0d70976354"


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


def labels_for_events(events, ann, categories):
    labels, reasons = {},{}
    for event,frames in events.items():
        per_frame=[ann.get(f["id"],[]) for f in frames]
        ids={category for values in per_frame for category in values}
        label=""
        if any(not values for values in per_frame):
            reason="missing_frame_annotation"
        elif len(ids)!=1:
            reason="conflicting_categories"
        elif any(len(values)!=1 for values in per_frame):
            reason="repeated_frame_annotation"
        else:
            category=categories[next(iter(ids))]
            if category["name"].casefold() in ("empty","human"):
                reason="non_target_source_category"
            else:
                label=str(category["id"])
                reason="known_consistent_source_label"
        labels[event]=label
        reasons[event]=reason
    return labels,reasons


def reference_pools(rows, labels):
    """Compare every train end with every test start; bounded blocks."""
    domains=defaultdict(lambda:defaultdict(list))
    for r in rows:
        if r["clock_id"]:
            domains[r["group"],r["clock_id"]][r["split"]].append(r)
    known={gap:Counter() for gap in THRESHOLDS}
    totals=Counter()
    comparisons=0
    for domain,by_split in domains.items():
        tr,te=by_split["train"],by_split["test"]
        if not tr or not te:
            continue
        starts=np.array([int(r["start_seconds"]) for r in te],dtype=np.int64)
        for i in range(0,len(tr),128):
            block=tr[i:i+128]
            ends=np.array([int(r["end_seconds"]) for r in block],dtype=np.int64)
            margins=starts[None,:]-ends[:,None]
            comparisons+=margins.size
            for gap in THRESHOLDS:
                mask=(margins>gap).all(axis=1)
                totals[gap]+=int(mask.sum())
                for r,ok in zip(block,mask):
                    label=labels[r["event_id"]]
                    if ok and label:
                        known[gap][domain+(label,)]+=1
    return known,totals,comparisons


def verify_and_screen(rows, labels, result):
    known,totals,comparisons=reference_pools(rows,labels)
    tests=Counter((r["group"],r["clock_id"],labels[r["event_id"]])
                  for r in rows if r["split"]=="test" and labels[r["event_id"]])
    test_labels={key[-1] for key in tests}
    labeled=sum(tests.values())
    test_total=sum(r["split"]=="test" for r in rows)
    support=result["label_support"]
    assert support["known_test_events"]==labeled
    assert support["unknown_test_events"]==test_total-labeled
    assert support["known_test_labels"]==len(test_labels)
    assert support["known_test_events_unknown_clock"]==sum(n for k,n in tests.items() if not k[1])
    for row,chrono in zip(support["gap_summary"],result["gap_summary"]):
        gap=row["gap_seconds"]
        pool=known[gap]
        gl={k[-1] for k in pool}
        g=sum(n for k,n in tests.items() if k[-1] in gl)
        loc=sum(n for k,n in tests.items() if k in pool)
        if gap==0:
            bg,bl=g,loc
        assert chrono["retained_train_events"]==totals[gap]
        expected={"gap_seconds":gap,"known_retained_train_events":sum(pool.values()),
            "unknown_retained_train_events":totals[gap]-sum(pool.values()),
            "known_retained_train_labels":len(gl),"known_test_labels_absent_globally":len(test_labels-gl),
            "known_test_events_without_label_globally":labeled-g,
            "known_test_events_without_label_same_domain":labeled-loc,
            "known_test_events_losing_label_globally":bg-g,
            "known_test_events_losing_label_same_domain":bl-loc}
        if row!=expected:
            raise AssertionError("Independent label support differs")
    eligible=defaultdict(list)
    for key,count in tests.items():
        group,clock,label=key
        if clock and count>=5 and known[0][key]>=10 and known[86400][key]>=10:
            eligible[group,clock].append(label)
    pairs=defaultdict(list)
    for domain,classes in eligible.items():
        for pair in combinations(sorted(classes),2):
            pairs[pair].append(domain)
    feasible=[]
    for pair,domains in pairs.items():
        if len(domains)<2:
            continue
        removed=sum(known[0][dom+(label,)]-known[86400][dom+(label,)] for dom in domains for label in pair)
        if removed:
            feasible.append((len(domains),sum(tests[dom+(label,)] for dom in domains for label in pair),removed))
    return comparisons,{"domains_with_at_least_two_eligible_labels":sum(len(v)>=2 for v in eligible.values()),
        "qualifying_label_pairs":len(feasible),
        "maximum_eligible_domains":max((v[0] for v in feasible),default=0),
        "maximum_known_test_events":max((v[1] for v in feasible),default=0),
        "maximum_removed_train_events":max((v[2] for v in feasible),default=0)}


def evaluate(events, ann, categories, plan, output):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN_SHA:
        raise ValueError("Locked future-window plan differs")
    with plan.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=len(events) or {r["event_id"] for r in rows}!=set(events):
        raise ValueError("Plan membership differs")
    labels,reasons=labels_for_events(events,ann,categories)
    quality=Counter(reasons.values())
    split_quality=defaultdict(Counter)
    for r in rows:
        split_quality[r["split"]][reasons[r["event_id"]]]+=1
    output.mkdir(parents=True,exist_ok=False)
    path=output/"labels.csv"
    with path.open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(("event_id","label"));w.writerows(sorted(labels.items()))
    aggregate={"source_archive_sha256":ARCHIVE_SHA,"source_metadata_sha256":METADATA_SHA,
        "plan_sha256":PLAN_SHA,"label_source_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "label_quality":dict(quality),"label_quality_by_split":{k:dict(v) for k,v in sorted(split_quality.items())}}
    if not any(r["split"]=="train" for r in rows) or not any(r["split"]=="test" for r in rows):
        aggregate["status"]="fixed_split_unavailable"
    else:
        result=audit_event_chronology(plan,THRESHOLDS,path)
        comparisons,screen=verify_and_screen(rows,labels,result)
        aggregate.update(status="audited",independently_checked_train_test_margins=comparisons,
                         chronology_counts=result["counts"],chronology_gaps=result["gap_summary"],
                         label_support=result["label_support"],pilot_screen=screen)
    (output/"metrics.json").write_text(json.dumps(aggregate,indent=2)+"\n",encoding="utf-8")
    return aggregate


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive",required=True,type=Path)
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--plan",type=Path,help="If supplied, evaluate the locked assignment; do not create one")
    a=parser.parse_args()
    events,ann,categories=load_source(a.archive)
    result=evaluate(events,ann,categories,a.plan,a.output) if a.plan else prepare_plan(events,a.output)
    print(json.dumps(result,indent=2))
