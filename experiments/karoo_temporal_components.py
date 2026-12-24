"""Verify exact temporal component partitions with independent explicit graph edges."""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

GAPS=(0,60,600,3600,86400)
PAIRS=(("train","validation"),("train","test"),("validation","test"))
SPLITS=("train","validation","test")


def verify(input_path,run,gap):
    with input_path.open(newline="",encoding="utf-8") as f:rows=list(csv.DictReader(f))
    report=json.loads((run/"temporal_components.json").read_text())
    assert report["source_sha256"]["metadata"]==hashlib.sha256(input_path.read_bytes()).hexdigest()
    assert report["gap_seconds"]==gap
    domains=defaultdict(list);unknown=set()
    for i,r in enumerate(rows):
        if r["clock_id"]:
            domains[r["group"],r["clock_id"]].append(i)
        else:unknown.add(i)
    parent=list(range(len(rows)));size=[1]*len(rows)
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i
    def union(i,j):
        a,b=root(i),root(j)
        if a==b:return
        if size[a]<size[b]:a,b=b,a
        parent[b]=a;size[a]+=size[b]
    direct=set();comparison_count=0;edge_count=0
    for indices in domains.values():
        starts=np.array([int(rows[i]["start_seconds"]) for i in indices],dtype=np.int64)
        ends=np.array([int(rows[i]["end_seconds"]) for i in indices],dtype=np.int64)
        n=len(indices);column=np.arange(n)[None,:]
        for offset in range(0,n,128):
            end=min(offset+128,n)
            rid=np.arange(offset,end)[:,None]
            # All pair gaps, not a sweep; only use strict upper triangle.
            distance=np.maximum(0,np.maximum(starts[offset:end,None]-ends[None,:],starts[None,:]-ends[offset:end,None]))
            upper=rid<column
            comparison_count+=int(upper.sum())
            ai,bi=np.nonzero(upper & (distance<=gap))
            edge_count+=len(ai)
            for a,b in zip(ai,bi):
                i,j=indices[offset+int(a)],indices[int(b)]
                union(i,j)
                if rows[i]["split"]!=rows[j]["split"]:direct.update((i,j))
    components=defaultdict(set)
    for i in range(len(rows)):
        if i not in unknown:components[root(i)].add(i)
    with (run/"temporal_component_review.csv").open(newline="",encoding="utf-8") as f:
        review=list(csv.DictReader(f))
    assert len(review)==len(rows)
    found=defaultdict(set);status_by_index={}
    for i,r in enumerate(review):
        assert int(r["input_data_row"])==i+1 and r["current_split"]==rows[i]["split"]
        status_by_index[i]=r["review_status"]
        if i in unknown:assert not r["component_number"] and r["review_status"]=="clock_unknown"
        else:found[r["component_number"]].add(i)
    assert {frozenset(v) for v in components.values()}=={frozenset(v) for v in found.values()}
    counts=Counter();sizes=Counter();cross_sizes=Counter();by_split=defaultdict(Counter);pairs=Counter();cross_groups=set()
    for members in components.values():
        n=len(members);sizes[n]+=1
        counts["component_count"]+=1
        counts["multi_event_components"]+=n>1;counts["singleton_components"]+=n==1
        counts["largest_component_events"]=max(counts["largest_component_events"],n)
        # Independent per-component endpoint criterion for existence of a distant pair.
        wide=max(int(rows[i]["start_seconds"]) for i in members)-min(int(rows[i]["end_seconds"]) for i in members)>gap
        counts["components_with_pairs_beyond_gap"]+=wide
        partition=Counter(rows[i]["split"] for i in members)
        crossing=len(partition)>1
        if crossing:
            counts["cross_split_components"]+=1
            counts["events_in_cross_split_components"]+=n;cross_sizes[n]+=1
            counts["cross_split_components_with_pairs_beyond_gap"]+=wide
            counts["minimum_events_not_retained_in_current_split"]+=n-max(partition.values())
            cross_groups.add(rows[next(iter(members))]["group"])
            for a,b in PAIRS:
                if a in partition and b in partition:pairs[a+"_"+b]+=1
        for i in members:
            s=by_split[rows[i]["split"]]
            if crossing:
                s["events_in_cross_split_components"]+=1
                key="events_with_direct_cross_split_neighbor" if i in direct else "transitive_only_events"
                s[key]+=1;counts[key]+=1
                expected="cross_partition_direct" if i in direct else "cross_partition_transitive"
            else:
                s["events_in_one_partition_components"]+=1
                expected="one_partition_component"
            assert status_by_index[i]==expected,(gap,i)
    for k in ("component_count","multi_event_components","singleton_components","largest_component_events",
              "components_with_pairs_beyond_gap","cross_split_components","events_in_cross_split_components",
              "events_with_direct_cross_split_neighbor","transitive_only_events","cross_split_components_with_pairs_beyond_gap",
              "minimum_events_not_retained_in_current_split"):
        assert report["counts"][k]==counts[k],(gap,k)
    assert report["counts"]["groups_with_cross_split_components"]==len(cross_groups)
    assert report["counts"]["events_with_declared_clock"]==len(rows)-len(unknown)
    assert report["counts"]["events_without_declared_clock"]==len(unknown)
    assert report["counts"]["camera_groups"]==len({r["group"] for r in rows})
    assert report["counts"]["clock_domains"]==len(domains)
    assert report["counts"]["event_records"]==len(rows)
    assert report["component_size_histogram"]==[{"events":n,"components":sizes[n],"cross_split_components":cross_sizes[n]} for n in sorted(sizes)]
    assert report["pairwise_crossing_components"]=={a+"_"+b:pairs[a+"_"+b] for a,b in PAIRS}
    for s in SPLITS:
        nr=sum(r["split"]==s for r in rows);missing=sum(rows[i]["split"]==s for i in unknown)
        expected={"event_records":nr,"events_with_declared_clock":nr-missing,"events_without_declared_clock":missing}
        expected.update({k:by_split[s][k] for k in ("events_in_cross_split_components","events_with_direct_cross_split_neighbor","transitive_only_events","events_in_one_partition_components")})
        assert report["split_plan"]["split_summary"][s]==expected
    text=(run/"temporal_components.json").read_text()
    assert all(r["event_id"] not in text for r in rows)
    print(json.dumps({"events":len(rows),"gap_seconds":gap,"explicit_pair_distances":comparison_count,
                      "edges":edge_count,"components":len(components),"reference_agrees":True}),flush=True)
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata",required=True,type=Path)
    p.add_argument("--run",required=True,type=Path)
    p.add_argument("--gap-seconds",required=True,type=int)
    a=p.parse_args();verify(a.metadata,a.run,a.gap_seconds)
