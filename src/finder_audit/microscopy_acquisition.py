"""Metadata-only diagnostic for declared order of homogeneous-label plates."""
from bisect import bisect_right
from collections import Counter, defaultdict
import re

from .microscopy_sites import _rows, SPLITS

FIELDS=("session_id","acquisition_id","plate_id","acquisition_order","split","label")
MAX_ORDER=2**63-1


def _order_summary(rows):
    grouped=defaultdict(list)
    for session,acq,plate,order,split,label in rows:
        grouped[session].append((order,label))
    stats=Counter()
    for entries in grouped.values():
        entries.sort()
        spans={}
        labels=[label for _,label in entries]
        for order,label in entries:
            span=spans.setdefault(label,[order,order])
            span[1]=order
        k=len(spans)
        pairs=k*(k-1)//2
        # Every nonoverlapping pair has exactly one earlier interval.
        starts=sorted(v[0] for v in spans.values())
        disjoint=sum(k-bisect_right(starts,end) for _,end in spans.values())
        stats["sessions"]+=1
        stats["single_label_sessions"]+=k==1
        stats["multi_label_sessions"]+=k>1
        stats["multi_label_sessions_with_all_disjoint_spans"]+=k>1 and disjoint==pairs
        stats["multi_label_sessions_with_any_disjoint_spans"]+=k>1 and disjoint>0
        stats["within_session_label_pairs"]+=pairs
        stats["disjoint_label_span_pairs"]+=disjoint
        stats["consecutive_selected_pairs"]+=len(labels)-1
        stats["consecutive_label_changes"]+=sum(a!=b for a,b in zip(labels,labels[1:]))
    keys=("sessions","single_label_sessions","multi_label_sessions",
          "multi_label_sessions_with_all_disjoint_spans","multi_label_sessions_with_any_disjoint_spans",
          "within_session_label_pairs","disjoint_label_span_pairs","consecutive_selected_pairs","consecutive_label_changes")
    return {k:stats[k] for k in keys}


def audit_microscopy_acquisition(metadata):
    fingerprint,records=_rows(metadata,FIELDS)
    units=[]
    seen_acq=set()
    seen_order=set()
    plate_labels={}
    plates=defaultdict(set)
    sessions=defaultdict(set)
    label_sessions=defaultdict(set)
    plate_counts=Counter()
    by_split=defaultdict(list)
    for session,acq,plate,order,split,label in records:
        if not re.fullmatch(r"0|[1-9][0-9]{0,18}",order) or int(order)>MAX_ORDER:
            raise ValueError("Acquisition order must be a canonical unsigned integer no greater than 2^63-1")
        order=int(order)
        if acq in seen_acq or (session,order) in seen_order:
            raise ValueError("Duplicate acquisition ID or order within session")
        if split not in SPLITS:
            raise ValueError("Unknown split")
        if plate in plate_labels and plate_labels[plate]!=label:
            raise ValueError("This diagnostic requires a single consistent label per physical plate")
        plate_labels[plate]=label
        seen_acq.add(acq)
        seen_order.add((session,order))
        plates[plate].add(split)
        sessions[session].add(split)
        label_sessions[label].add(session)
        plate_counts[plate]+=1
        row=(session,acq,plate,order,split,label)
        units.append(row)
        by_split[split].append(row)
    if not units:
        raise ValueError("No declared acquisitions")
    train_labels={r[5] for r in by_split["train"]}
    summary={}
    order_stats={"all":_order_summary(units)}
    for split in SPLITS:
        rows=by_split[split]
        labels={r[5] for r in rows}
        summary[split]={"acquisition_records":len(rows),"plates":len({r[2] for r in rows}),
                        "sessions":len({r[0] for r in rows}),"labels":len(labels),
                        "labels_absent_from_train":len(labels-train_labels)}
        order_stats[split]=_order_summary(rows)
    return {"schema_version":1,"dataset_format":"Microscopy acquisition order","scope":"declared_homogeneous_plate_acquisition_order",
            "source_sha256":{"metadata":fingerprint},
            "counts":{"acquisition_records":len(units),"plates":len(plates),"sessions":len(sessions),
                      "labels":len(label_sessions),"plates_with_repeat_acquisitions":sum(n>1 for n in plate_counts.values()),
                      "labels_in_one_session":sum(len(s)==1 for s in label_sessions.values()),
                      "cross_split_plates":sum(len(s)>1 for s in plates.values()),
                      "cross_split_sessions":sum(len(s)>1 for s in sessions.values())},
            "order_diagnostics":order_stats,
            "split_plan":{"assignment_scope":"declared_acquisition_records","split_summary":summary},
            "limitations":["One declared, homogeneous plate label per physical plate, one row per acquisition; mixed-label plates are not supported.",
                           "Session and ordinal are explicitly supplied; Finder never infers time from file names, row order or IDs. Orders are comparable only within a declared session.",
                           "Disjoint label spans signal a potential acquisition-order confound, not causal attribution, statistical significance, biological identity or model performance.",
                           "Consecutive pairs are consecutive selected records, not necessarily consecutive instrument acquisitions; subset and repeated-acquisition counts do not demonstrate independent samples.",
                           "Single-label sessions have no within-session label pairs. Session and physical plate overlap refer to declared identifiers only. No images, labels, IDs or individual orders are exported."]}
