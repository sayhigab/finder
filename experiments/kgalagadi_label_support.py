"""Reproduce the pinned label support extension without accessing photographs."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import zipfile

from finder_audit.event_chronology import audit_event_chronology
from finder_audit.event_temporal import THRESHOLDS
from snapshot_chronology import SOURCES

PLAN_SHA = "e73ef7ec82f79278a6826470c4098b31adf671d932408105cf485007d9d83d44"


def unique(records):
    table = {r["id"]: r for r in records}
    if len(table) != len(records):
        raise ValueError("Duplicate source ID")
    return table


def prepare(archive, plan, output):
    archive_sha, metadata_sha, member, event_count, image_count, annotation_count, _ = SOURCES["kgalagadi"]
    if archive.stat().st_size > 20_000_000 or hashlib.sha256(archive.read_bytes()).hexdigest() != archive_sha:
        raise ValueError("Archive differs")
    with zipfile.ZipFile(archive) as z:
        if z.namelist() != [member] or z.getinfo(member).file_size > 64*1024**2:
            raise ValueError("Unexpected archive")
        raw = z.read(member)
    if hashlib.sha256(raw).hexdigest() != metadata_sha or hashlib.sha256(plan.read_bytes()).hexdigest() != PLAN_SHA:
        raise ValueError("Pinned metadata or plan differs")
    source = json.loads(raw)
    images, annotations, categories = (unique(source[k]) for k in ("images", "annotations", "categories"))
    if len(images) != image_count or len(annotations) != annotation_count:
        raise ValueError("Unexpected source counts")
    events = defaultdict(list)
    for frame in images.values():
        events[frame["seq_id"]].append(frame["id"])
    ann = defaultdict(list)
    for a in annotations.values():
        if a["image_id"] not in images or a["category_id"] not in categories:
            raise ValueError("Dangling source annotation")
        if a["seq_id"] != images[a["image_id"]]["seq_id"]:
            raise ValueError("Conflicting source membership")
        ann[a["image_id"]].append(a["category_id"])
    with plan.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != event_count or set(events) != {r["event_id"] for r in rows}:
        raise ValueError("Locked membership differs")
    labels = {}
    quality = Counter()
    quality_by_split = defaultdict(Counter)
    for r in rows:
        event = r["event_id"]
        frame_annotations = [ann[frame] for frame in events[event]]
        classes = {c for a in frame_annotations for c in a}
        label = ""
        if any(not a for a in frame_annotations):
            reason = "missing_frame_annotation"
        elif len(classes) != 1:
            reason = "conflicting_categories"
        elif any(len(a) != 1 for a in frame_annotations):
            reason = "repeated_frame_annotation"
        else:
            category = categories[next(iter(classes))]
            if category["name"].casefold() in ("human", "empty"):
                reason = "non_target_source_category"
            else:
                reason = "known_consistent_source_label"
                label = str(category["id"])
        labels[event] = label
        quality[reason] += 1
        quality_by_split[r["split"]][reason] += 1
        if any(images[frame]["location"] != r["group"] for frame in events[event]):
            raise ValueError("Pinned location differs")
    output.mkdir(parents=True, exist_ok=False)
    path = output/"labels.csv"
    with path.open("x", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(("event_id", "label"))
        w.writerows(sorted(labels.items()))
    result = audit_event_chronology(plan, THRESHOLDS, path)
    # Independent direct comparisons against every comparable test start.
    domain_tests = defaultdict(list)
    for r in rows:
        if r["split"] == "test" and r["clock_id"]:
            domain_tests[r["group"],r["clock_id"]].append(int(r["start_seconds"]))
    candidates = []
    checks = 0
    for r in rows:
        if r["split"] != "train" or not r["clock_id"]:
            continue
        domain = (r["group"],r["clock_id"])
        margins = [start-int(r["end_seconds"]) for start in domain_tests[domain]]
        checks += len(margins)
        if margins:
            candidates.append((r, margins))
    tests = [r for r in rows if r["split"] == "test" and labels[r["event_id"]]]
    test_classes = {labels[r["event_id"]] for r in tests}
    test_local = Counter((r["group"],r["clock_id"],labels[r["event_id"]]) for r in tests)
    pools = {}
    for row in result["label_support"]["gap_summary"]:
        gap = row["gap_seconds"]
        pool = [r for r,margins in candidates if all(m>gap for m in margins)]
        known = [r for r in pool if labels[r["event_id"]]]
        gl = {labels[r["event_id"]] for r in known}
        loc = Counter((r["group"],r["clock_id"],labels[r["event_id"]]) for r in known)
        pools[gap] = loc
        global_count = sum(labels[r["event_id"]] in gl for r in tests)
        local_count = sum((r["group"],r["clock_id"],labels[r["event_id"]]) in loc for r in tests)
        if gap == 0:
            bg,bl = global_count,local_count
        expected = dict(gap_seconds=gap,known_retained_train_events=len(known),
            unknown_retained_train_events=len(pool)-len(known),known_retained_train_labels=len(gl),
            known_test_labels_absent_globally=len(test_classes-gl),
            known_test_events_without_label_globally=len(tests)-global_count,
            known_test_events_without_label_same_domain=len(tests)-local_count,
            known_test_events_losing_label_globally=bg-global_count,
            known_test_events_losing_label_same_domain=bl-local_count)
        if expected != row:
            raise AssertionError("Independent label support differs")
    # Predeclared feasibility only: same pair of labels in >=2 domains,
    # with at least one event removed by 24h for that pair within those domains.
    eligible = defaultdict(list)
    for (group,clock,label),count in test_local.items():
        if clock and count>=5 and pools[0][group,clock,label]>=10 and pools[86400][group,clock,label]>=10:
            eligible[group,clock].append(label)
    pairs=defaultdict(list)
    for domain,classes in eligible.items():
        for pair in combinations(sorted(classes),2):
            pairs[pair].append(domain)
    feasible=[]
    for pair,domains in pairs.items():
        if len(domains)<2:
            continue
        removed=sum(pools[0][dom+(label,)]-pools[86400][dom+(label,)] for dom in domains for label in pair)
        if removed:
            feasible.append({"eligible_domains":len(domains),"removed_train_events":removed,
                "known_test_events":sum(test_local[dom+(label,)] for dom in domains for label in pair)})
    # Do not disclose classes or domain identities, even in the screening.
    aggregate={"protocol":"KGALAGADI_LABEL_SUPPORT_PROTOCOL.md","source_archive_sha256":archive_sha,
        "source_metadata_sha256":metadata_sha,"plan_sha256":PLAN_SHA,
        "label_quality":dict(quality),"label_quality_by_split":{k:dict(v) for k,v in sorted(quality_by_split.items())},
        "independently_checked_train_test_margins":checks,
        "label_source_sha256":result["source_sha256"]["labels"],"label_support":result["label_support"],
        "pilot_screen":{"domains_with_at_least_two_eligible_labels":sum(len(v)>=2 for v in eligible.values()),
                        "qualifying_label_pairs":len(feasible),
                        "maximum_eligible_domains":max((x["eligible_domains"] for x in feasible),default=0),
                        "maximum_known_test_events":max((x["known_test_events"] for x in feasible),default=0),
                        "maximum_removed_train_events":max((x["removed_train_events"] for x in feasible),default=0)}}
    (output/"metrics.json").write_text(json.dumps(aggregate,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(aggregate,indent=2))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();prepare(a.archive,a.plan,a.output)
