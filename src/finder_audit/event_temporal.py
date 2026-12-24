"""Metadata-only cross-partition temporal proximity on declared clock domains."""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
import csv
import hashlib
from io import StringIO
from pathlib import Path
import re

from .microscopy_sites import SPLITS,MAX_BYTES,MAX_ROWS

FIELDS=("event_id","group","split","clock_id","start_seconds","end_seconds")
THRESHOLDS=(0,60,600,3600,86400)
PARTITION_PAIRS=(("train","validation"),("train","test"),("validation","test"))
MAX_SECONDS=2**63-1


def _text(value,empty=False):
    return (isinstance(value,str) and (empty or bool(value)) and len(value)<=256
            and value.strip()==value and not any(ord(c)<32 or ord(c)==127 for c in value))


def _seconds(value):
    if not re.fullmatch(r"0|[1-9][0-9]{0,18}",value) or int(value)>MAX_SECONDS:
        raise ValueError("Clock seconds must be canonical nonnegative integers <= 2^63-1")
    return int(value)


def _parse(raw):
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(FIELDS):raise ValueError("Temporal metadata requires exact documented columns")
    seen=set()
    for index,row in enumerate(reader,1):
        if index>MAX_ROWS:raise ValueError("Temporal metadata exceeds 500,000 rows")
        if None in row or any(not _text(value,empty=key in ("clock_id","start_seconds","end_seconds"))
                              for key,value in row.items()):
            raise ValueError("Malformed temporal metadata row")
        event,group,split,clock,start,end=(row[k] for k in FIELDS)
        if event in seen or split not in SPLITS:raise ValueError("Repeated event ID or unknown split")
        seen.add(event)
        if clock or start or end:
            if not (clock and start and end):raise ValueError("Supply an explicit clock and both bounds, or leave all three empty")
            a,b=_seconds(start),_seconds(end)
            if a>b:raise ValueError("Event start must not follow event end")
            yield event,group,split,clock,a,b
        else:
            yield event,group,split,None,None,None


def _directional(a,b,thresholds=THRESHOLDS):
    """Count pairs, and distinct A records with a match for each threshold.

    A whole interval [s,e] is within T seconds of a B interval iff
    B.start <= e+T and B.end >= s-T. All intervals are valid, so
    intervals ending before s-T are a subset of those starting by e+T.
    Subtract binary-search counts instead of materializing any pair.
    """
    starts=sorted(s for s,e in b)
    ends=sorted(e for s,e in b)
    totals=[0]*len(thresholds);support=[0]*len(thresholds)
    for start,end in a:
        for i,threshold in enumerate(thresholds):
            count=bisect_right(starts,end+threshold)-bisect_left(ends,start-threshold)
            totals[i]+=count
            support[i]+=count>0
    return totals,support


def audit_event_temporal(metadata):
    # Hash exactly the bytes parsed, not a later read of changed input.
    with Path(metadata).open("rb") as handle:
        raw=handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Temporal metadata exceeds 64 MiB")
    fingerprint=hashlib.sha256(raw).hexdigest()
    # _parse uses a single snapshot; no file path or timestamp in aggregates.
    rows=_parse(raw)
    groups=defaultdict(Counter)
    domains=defaultdict(lambda:defaultdict(list))
    known=Counter();unknown=Counter()
    for event,group,split,clock,start,end in rows:
        groups[group][split]+=1
        if clock is None:unknown[split]+=1
        else:
            domains[group,clock][split].append((start,end))
            known[split]+=1
    if not groups:raise ValueError("No declared event records")
    summary={}
    for split in SPLITS:
        summary[split]={"event_records":known[split]+unknown[split],"events_with_declared_clock":known[split],
                        "events_without_declared_clock":unknown[split],"camera_groups":sum(split in s for s in groups.values())}
    pair_summaries={}
    for first,second in PARTITION_PAIRS:
        total_pairs=sum(s[first]*s[second] for s in groups.values())
        same_groups=sum(first in s and second in s for s in groups.values())
        comparable=0;comparable_groups=set();clock_domains=0;first_support=second_support=0
        pairs=[0]*len(THRESHOLDS);first_near=[0]*len(THRESHOLDS);second_near=[0]*len(THRESHOLDS)
        near_groups=[set() for _ in THRESHOLDS]
        for (group,clock),by_split in domains.items():
            a=by_split.get(first,());b=by_split.get(second,())
            if not a or not b:continue
            comparable+=len(a)*len(b);clock_domains+=1;comparable_groups.add(group)
            first_support+=len(a);second_support+=len(b)
            counts,x=_directional(a,b)
            reverse,y=_directional(b,a)
            if counts!=reverse:raise AssertionError("Temporal pair counts disagree by direction")
            for i,count in enumerate(counts):
                pairs[i]+=count;first_near[i]+=x[i];second_near[i]+=y[i]
                if count:near_groups[i].add(group)
        pair_summaries[first+"_"+second]={"same_group_pairs":total_pairs,"comparable_pairs":comparable,
              "uncomparable_same_group_pairs":total_pairs-comparable,"shared_groups":same_groups,
              "comparable_groups":len(comparable_groups),"comparable_clock_domains":clock_domains,
              "first_events_with_comparable":first_support,"second_events_with_comparable":second_support,
              "thresholds":[{"threshold_seconds":t,"pairs_within_threshold":pairs[i],
                             "first_events_within_threshold":first_near[i],"second_events_within_threshold":second_near[i],
                             "groups_within_threshold":len(near_groups[i])} for i,t in enumerate(THRESHOLDS)]}
    clock_count=Counter(group for group,clock in domains)
    return {"schema_version":1,"dataset_format":"Event temporal proximity","scope":"declared_group_clock_intervals_only",
            "source_sha256":{"metadata":fingerprint},
            "counts":{"event_records":sum(known.values())+sum(unknown.values()),"camera_groups":len(groups),
                      "clock_domains":len(domains),"events_with_declared_clock":sum(known.values()),
                      "events_without_declared_clock":sum(unknown.values()),
                      "groups_with_multiple_clock_domains":sum(n>1 for n in clock_count.values()),
                      "cross_split_groups":sum(len(s)>1 for s in groups.values())},
            "split_plan":{"assignment_scope":"declared_events","split_summary":summary},
            "temporal_pairs":pair_summaries,
            "limitations":["Seconds and clock domain are explicitly supplied. No timestamps, time zones, or clock identity are inferred from file names, labels, or group IDs.",
                           "Only events in the same declared group and clock domain are compared. Missing clocks and incomparable same-group pairs are counted separately.",
                           "Distance is the nonnegative gap between closed intervals; overlapping or touching intervals have distance zero.",
                           "Threshold counts are cumulative, exact, and count pairs and distinct matched events separately. They are not a measure of independent encounters or duplicate image content.",
                           "Temporal similarity can indicate serial dependence, not proof of the same individual or model leakage. No images, labels, model, raw IDs, or recorded times are exported."]}
