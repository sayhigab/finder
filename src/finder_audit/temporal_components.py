"""Transitive temporal grouping for manual review, never split assignment."""
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
import hashlib
from pathlib import Path

from .event_temporal import _parse, MAX_SECONDS,MAX_BYTES,SPLITS,PARTITION_PAIRS


def _components(records,gap):
    """Sorted closed intervals; a new component starts beyond running max end.

    Each yielded group is exactly a connected component of the graph whose
    edges join intervals at gap <= threshold. Records are (start,end,row,split).
    No edge list is constructed.
    """
    current=[]
    max_end=None
    for item in sorted(records):
        start,end,_,_=item
        if current and start>max_end+gap:
            yield current
            current=[];max_end=None
        current.append(item)
        max_end=end if max_end is None else max(max_end,end)
    if current:yield current


def _direct_crossing(records,gap):
    by=defaultdict(list)
    for start,end,row,split in records:
        by[split].append((start,end))
    bounds={s:(sorted(a for a,b in r),sorted(b for a,b in r)) for s,r in by.items()}
    direct=set()
    for start,end,row,split in records:
        for other,(starts,ends) in bounds.items():
            if other!=split and bisect_right(starts,end+gap)>bisect_left(ends,start-gap):
                direct.add(row)
                break
    return direct


def audit_temporal_components(metadata,gap_seconds,*,include_private_review=False):
    if type(gap_seconds) is not int or not 0<=gap_seconds<=MAX_SECONDS:
        raise ValueError("Gap must be a nonnegative integer <= 2^63-1")
    if type(include_private_review) is not bool:raise ValueError("Explicit boolean review option required")
    with Path(metadata).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Temporal metadata exceeds 64 MiB")
    fingerprint=hashlib.sha256(raw).hexdigest()
    domains=defaultdict(list);groups=set()
    known=Counter();unknown=Counter();review=[]
    for ordinal,(_,group,split,clock,start,end) in enumerate(_parse(raw),1):
        groups.add(group)
        if clock is None:
            unknown[split]+=1
            if include_private_review:review.append((ordinal,"",split,"clock_unknown"))
        else:
            known[split]+=1
            domains[group,clock].append((start,end,ordinal,split))
    if not groups:raise ValueError("No declared events")
    counts=Counter();histogram=Counter();crossing_sizes=Counter()
    by_split=defaultdict(Counter);pairwise=Counter();crossing_groups=set()
    component_number=0
    for (group,clock),records in sorted(domains.items()):
        for comp in _components(records,gap_seconds):
            component_number+=1
            n=len(comp);histogram[n]+=1
            partition=Counter(r[3] for r in comp)
            counts["component_count"]+=1
            counts["multi_event_components"]+=n>1
            counts["singleton_components"]+=n==1
            counts["largest_component_events"]=max(counts["largest_component_events"],n)
            # A pair farther apart than the edge gap exists iff the latest
            # start is farther than gap from the earliest end.
            extended=max(r[0] for r in comp)-min(r[1] for r in comp)>gap_seconds
            counts["components_with_pairs_beyond_gap"]+=extended
            crossing=len(partition)>1
            direct=set()
            if crossing:
                crossing_groups.add(group);crossing_sizes[n]+=1
                direct=_direct_crossing(comp,gap_seconds)
                if not direct:raise AssertionError("Crossing component must have a cross-split edge")
                counts["cross_split_components"]+=1
                counts["events_in_cross_split_components"]+=n
                counts["events_with_direct_cross_split_neighbor"]+=len(direct)
                counts["transitive_only_events"]+=n-len(direct)
                counts["cross_split_components_with_pairs_beyond_gap"]+=extended
                counts["minimum_events_not_retained_in_current_split"]+=n-max(partition.values())
                for first,second in PARTITION_PAIRS:
                    if first in partition and second in partition:pairwise[first+"_"+second]+=1
            for _,_,row,split in comp:
                if crossing:
                    by_split[split]["events_in_cross_split_components"]+=1
                    by_split[split]["events_with_direct_cross_split_neighbor"]+=row in direct
                    by_split[split]["transitive_only_events"]+=row not in direct
                    status="cross_partition_direct" if row in direct else "cross_partition_transitive"
                else:
                    by_split[split]["events_in_one_partition_components"]+=1
                    status="one_partition_component"
                if include_private_review:review.append((row,component_number,split,status))
    known_total=sum(known.values())
    count_keys=("component_count","multi_event_components","singleton_components","largest_component_events",
      "components_with_pairs_beyond_gap","cross_split_components","events_in_cross_split_components",
      "events_with_direct_cross_split_neighbor","transitive_only_events","cross_split_components_with_pairs_beyond_gap",
      "minimum_events_not_retained_in_current_split")
    split_keys=("events_in_cross_split_components","events_with_direct_cross_split_neighbor",
                "transitive_only_events","events_in_one_partition_components")
    report={"schema_version":1,"dataset_format":"Temporal components","scope":"declared_clock_temporal_components_review_only",
            "source_sha256":{"metadata":fingerprint},"gap_seconds":gap_seconds,
            "counts":{"event_records":known_total+sum(unknown.values()),"camera_groups":len(groups),"clock_domains":len(domains),
                      "events_with_declared_clock":known_total,"events_without_declared_clock":sum(unknown.values()),
                      "groups_with_cross_split_components":len(crossing_groups),
                      **{k:counts[k] for k in count_keys}},
            "component_size_histogram":[{"events":n,"components":histogram[n],"cross_split_components":crossing_sizes[n]} for n in sorted(histogram)],
            "pairwise_crossing_components":{first+"_"+second:pairwise[first+"_"+second] for first,second in PARTITION_PAIRS},
            "split_plan":{"assignment_scope":"declared_events","split_summary":{
                s:{"event_records":known[s]+unknown[s],"events_with_declared_clock":known[s],
                   "events_without_declared_clock":unknown[s],**{k:by_split[s][k] for k in split_keys}} for s in SPLITS}},
            "limitations":["Only same-group, same-declared-clock intervals are connected at the explicit inclusive gap. Unknown-clock events remain ungrouped, not proven independent.",
                           "Components are transitive: not every pair of member events will be within the gap.",
                           "Direct cross-split neighbors are distinguished from events linked only through a chain. Components do not identify duplicates, individuals, or causal model leakage.",
                           "Minimum events not retained is an arithmetic lower bound for forcing each known component into a single existing partition, ignoring all other constraints. It is not a recommended assignment or deletion count.",
                           "No source records, timestamps, labels or assignments are changed. The optional private review lists input data-row ordinals and existing splits only; never publish it with source metadata."]}
    if include_private_review:review.sort()
    return report,review if include_private_review else None
