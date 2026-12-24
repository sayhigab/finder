"""Summarize cross-split candidate support by declared event, not frame count."""
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
from pathlib import Path

from .event_temporal import THRESHOLDS, _seconds, _text
from .microscopy_sites import MAX_BYTES, MAX_ROWS
from .provenance import file_sha256, verify_scan_inputs
from .review import DECISIONS
from .visual_review import MAX_INPUT, _read_scan, _rows

CLOCK_FIELDS = ("group", "sequence", "clock_id", "start_seconds", "end_seconds")
ALGORITHMS = {"dhash64_grayscale", "phash64_grayscale", "sift_homography_v1"}


def _clock_table(path, declared):
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Clock metadata exceeds 64 MiB")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames != list(CLOCK_FIELDS):
        raise ValueError("Clock metadata requires exact documented columns")
    clocks = {}
    for index,row in enumerate(reader,1):
        if index>MAX_ROWS or None in row or any(not _text(v,empty=k in CLOCK_FIELDS[2:]) for k,v in row.items()):
            raise ValueError("Invalid or oversized clock table")
        group,seq,clock,start,end = (row[k] for k in CLOCK_FIELDS)
        key = (group,seq)
        if key not in declared or key in clocks:
            raise ValueError("Unknown or repeated declared event in clock table")
        if clock or start or end:
            if not (clock and start and end):
                raise ValueError("Declare a clock and both bounds, or leave all three blank")
            a,b = _seconds(start),_seconds(end)
            if a>b:
                raise ValueError("Event start must not follow end")
            clocks[key] = (clock,a,b)
        else:
            clocks[key] = None
    if clocks.keys()!=declared:
        raise ValueError("Clock table must cover every declared event")
    return clocks,hashlib.sha256(raw).hexdigest()


def _gap(first,second,clocks):
    if first==second:
        return "same_event",None
    if first[0]!=second[0]:
        return "different_group",None
    if clocks is None:
        return "clock_not_supplied",None
    x,y=clocks[first],clocks[second]
    if x is None or y is None:
        return "unknown_clock",None
    if x[0]!=y[0]:
        return "different_clock",None
    return "comparable",max(0,x[1]-y[2],y[1]-x[2])


def _counts(rows):
    # Each row is a decision, support category and optional interval gap.
    d=Counter(r[0] for r in rows)
    c=Counter(r[1] for r in rows)
    return {"pairs":len(rows),
            "decisions":{k:d[k] for k in sorted(set(DECISIONS)|set(d))},
            "clock_support":dict(sorted(c.items())),
            "within_threshold":[{"threshold_seconds":t,
                "pairs":sum(r[2] is not None and r[2]<=t for r in rows)} for t in THRESHOLDS]}


def summarize_candidates(samples, near, decisions, clocks=None):
    """Validated manifest rows and candidate identities only; no inferred event labels."""
    if len(near["candidates"])!=len(decisions):
        raise ValueError("Decision support mismatch")
    if near.get("algorithm") not in ALGORITHMS:
        raise ValueError("Unsupported scan algorithm")
    if near["algorithm"]=="sift_homography_v1":
        by_split=Counter(s.split for s in samples)
        total=(len(samples)**2-sum(n*n for n in by_split.values()))//2
        processed=near.get("processed_pairs")
        if near.get("total_cross_split_pairs")!=total:
            raise ValueError("Geometry pair universe differs from manifest")
        unit="cross_split_pairs"
    else:
        total=len(samples)
        processed=near.get("processed_samples")
        unit="samples"
    if type(processed) is not int or not 0<=processed<=total:
        raise ValueError("Invalid scan progress")
    if near["search_complete"] and processed!=total:
        raise ValueError("Complete scan must cover its declared universe")
    frame_rows=[]
    event_pairs=defaultdict(set)
    pair_gaps={}
    same_events=set()
    seen=set()
    participating=set()
    for pair,decision in zip(near["candidates"],decisions,strict=True):
        a,b=pair["first_sample"],pair["second_sample"]
        if (a,b) in seen:
            raise ValueError("Repeated pair of sample ordinals")
        seen.add((a,b))
        first,second=samples[a-1],samples[b-1]
        x,y=(first.group,first.sequence),(second.group,second.sequence)
        participating.update((x,y))
        key=tuple(sorted((x,y)))
        scope,gap=_gap(x,y,clocks)
        frame_rows.append((decision,scope,gap))
        if x==y:
            same_events.add(x)
        else:
            event_pairs[key].add(decision)
            pair_gaps[key]=(scope,gap)
    # Do not call a pair of one event with itself two independent events.
    distinct_rows=[(next(iter(labels)) if len(labels)==1 else "mixed",*pair_gaps[key])
                   for key,labels in event_pairs.items()]
    return {"scope":"returned_cross_split_candidates_only",
            "search_complete":near["search_complete"],
            "algorithm":near["algorithm"],
            "search_progress":{"unit":unit,"processed":processed,"total":total},
            "manifest_samples":len(samples),
            "declared_events":len({(s.group,s.sequence) for s in samples}),
            "participating_events":len(participating),
            "same_event_frame_pairs":sum(r[1]=="same_event" for r in frame_rows),
            "same_events_with_candidates":len(same_events),
            "clock_supplied":clocks is not None,
            "frame_pairs":_counts(frame_rows),
            "distinct_event_pairs":_counts(distinct_rows)}


def audit_candidate_support(run,manifest,review=None,clock=None):
    if Path(manifest).stat().st_size>MAX_BYTES:
        raise ValueError("Manifest exceeds 64 MiB")
    run_path=Path(run)/"run.json"
    if run_path.stat().st_size>MAX_INPUT or (review is not None and Path(review).stat().st_size>MAX_INPUT):
        raise ValueError("Scan record or review exceeds 16 MiB")
    record_sha=file_sha256(run_path)
    rec,scan,samples,scan_sha = _read_scan(run,manifest)
    if len(samples)>MAX_ROWS:
        raise ValueError("Manifest exceeds 500,000 samples")
    near=scan["near_duplicates"]
    if near.get("algorithm") not in ALGORITHMS:
        raise ValueError("Unsupported scan algorithm")
    review_sha=file_sha256(review) if review is not None else None
    _,rows=_rows(near,samples,review)
    clocks,clock_sha=(None,None) if clock is None else _clock_table(clock,{(s.group,s.sequence) for s in samples})
    result=summarize_candidates(samples,near,[row[-2] for row in rows],clocks)
    verify_scan_inputs(manifest,samples,rec)
    if file_sha256(Path(run)/"scan.json")!=scan_sha or file_sha256(run_path)!=record_sha:
        raise ValueError("Source scan changed during audit")
    if review is not None and file_sha256(review)!=review_sha:
        raise ValueError("Review changed during audit")
    if clock is not None and file_sha256(clock)!=clock_sha:
        raise ValueError("Clock metadata changed during audit")
    return {"schema_version":1,"dataset_format":"Candidate event support",
            "source_sha256":{"scan":scan_sha,"run_record":record_sha,"manifest":rec["manifest_sha256"],
                             "ordered_images":rec["ordered_image_sha256_digest"],
                             "review":review_sha,"clock":clock_sha},
            **result,
            "limitations":"Returned candidates only; incomplete search is not evidence of absence. "
                "Events are declared group/sequence keys, not verified individuals or independent encounters. "
                "Review decisions are supplied annotations, not verified duplicate truth. "
                "Only distinct events within the same group and explicitly comparable clock are timed. "
                "No source changes, deletion or reassignment."}
