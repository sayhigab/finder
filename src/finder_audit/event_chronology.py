"""Audit a fixed future test set under explicitly declared elapsed-time buffers."""
from bisect import bisect_left
from collections import Counter, defaultdict
import hashlib
from pathlib import Path

from .event_temporal import _parse, MAX_BYTES, MAX_SECONDS
from .chronology_labels import read_labels, LabelSupport

MAX_GAPS = 32


def audit_event_chronology(metadata, gaps, labels_path=None):
    # Exactly the snapshot parsed is hashed, with no source data in the output.
    gaps=list(gaps)
    if (not 1<=len(gaps)<=MAX_GAPS or any(type(x) is not int or not 0<=x<=MAX_SECONDS for x in gaps)
            or len(set(gaps))!=len(gaps)):
        raise ValueError("Supply 1–32 distinct explicit nonnegative integer gaps <= 2^63-1")
    gaps.sort()
    with Path(metadata).open("rb") as handle:
        raw=handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Chronology metadata exceeds 64 MiB")
    labels, label_digest = read_labels(labels_path) if labels_path is not None else (None, None)
    label_support = LabelSupport(gaps) if labels is not None else None
    domains=defaultdict(lambda:defaultdict(list))
    totals=Counter()
    unknown=Counter()
    groups=set()
    for event,group,split,clock,start,end in _parse(raw):
        label = ""
        if labels is not None:
            if event not in labels:
                raise ValueError("Event label CSV must cover exactly the declared events")
            label = labels.pop(event)
            if split == "test":
                label_support.add_test(label, clock)
        totals[split]+=1
        groups.add(group)
        if clock is None:
            unknown[split]+=1
        else:
            domains[group,clock][split].append((start,end,label))
    if labels:
        raise ValueError("Event label CSV contains undeclared events")
    if not totals:
        raise ValueError("No declared event records")
    train=totals["train"]
    test=totals["test"]
    if not train or not test:
        raise ValueError("An explicit fixed train and test set is required")
    counts={"event_records":sum(totals.values()),"groups":len(groups),
            "clock_domains":len(domains),"train_events":train,"test_events":test,
            "validation_events":totals["validation"],"train_unknown_clock":unknown["train"],
            "test_unknown_clock":unknown["test"],"validation_unknown_clock":unknown["validation"],
            "train_without_comparable_test":0,"test_without_comparable_train":0,
            "train_later_or_at_cutoff":0,"train_straddle_or_touch":0,
            "train_strictly_before":0,"test_clock_domains":0,
            "test_domains_with_comparable_train":0,"test_domains_with_strict_train":0,
            "test_events_with_strict_train":0}
    retained=[0]*len(gaps)
    supported=[0]*len(gaps)
    supporting_domains=[0]*len(gaps)
    supporting_groups=[set() for _ in gaps]
    strict_groups=set()
    for (group,clock),s in domains.items():
        before=s.get("train",[])
        after=s.get("test",[])
        if not after:
            counts["train_without_comparable_test"]+=len(before)
            continue
        counts["test_clock_domains"]+=1
        if not before:
            counts["test_without_comparable_train"]+=len(after)
            continue
        counts["test_domains_with_comparable_train"]+=1
        cutoff=min(start for start,end,label in after)
        earlier=[]
        earlier_labels=[]
        for start,end,label in before:
            if start>=cutoff:
                counts["train_later_or_at_cutoff"]+=1
            elif end>=cutoff:
                counts["train_straddle_or_touch"]+=1
            else:
                earlier.append(end)
                if label_support is not None:
                    earlier_labels.append((end,label))
        counts["train_strictly_before"]+=len(earlier)
        if earlier:
            counts["test_domains_with_strict_train"]+=1
            counts["test_events_with_strict_train"]+=len(after)
            strict_groups.add(group)
        if label_support is not None:
            label_support.add_domain(cutoff, earlier_labels, after)
        earlier.sort()
        for i,gap in enumerate(gaps):
            # End must be strictly less than boundary minus gap. A gap
            # exactly equal to the requested exclusion threshold is removed.
            n=bisect_left(earlier,cutoff-gap)
            retained[i]+=n
            if n:
                supported[i]+=len(after)
                supporting_domains[i]+=1
                supporting_groups[i].add(group)
    if train!=sum(counts[k] for k in ("train_unknown_clock","train_without_comparable_test",
                 "train_later_or_at_cutoff","train_straddle_or_touch","train_strictly_before")):
        raise AssertionError("Train support accounting differs")
    counts["test_groups_with_strict_train"]=len(strict_groups)
    result = {"schema_version":1,"dataset_format":"Fixed-test chronology",
            "scope":"declared_train_and_fixed_test_group_clock_intervals",
            "source_sha256":{"metadata":hashlib.sha256(raw).hexdigest()},
            "counts":counts,
            "gap_summary":[{"gap_seconds":g,"retained_train_events":retained[i],
                           "strict_train_events_excluded_by_gap":counts["train_strictly_before"]-retained[i],
                           "fixed_test_events":test,"test_events_with_retained_train":supported[i],
                           "test_events_without_retained_train":test-supported[i],
                           "test_domains_with_retained_train":supporting_domains[i],
                           "test_domains_losing_strict_train":counts["test_domains_with_strict_train"]-supporting_domains[i],
                           "test_groups_with_retained_train":len(supporting_groups[i])}
                           for i,g in enumerate(gaps)],
            "limitations":"Fixed declared test events; no training, inference, reassignment or source edits. "
                "Validation events are not used. Unknown or incomparable clock domains are unsupported, "
                "not safe negatives. The earliest test start bounds the entire same-domain training pool. "
                "Retained support describes a hypothetical filter, not a recommendation or evidence of independence."}
    if label_support is not None:
        result["source_sha256"]["labels"] = label_digest
        result["label_support"] = label_support.summarize(result["gap_summary"], test)
    return result
