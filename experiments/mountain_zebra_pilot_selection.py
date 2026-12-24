"""Deterministic matched temporal exposure cohort; metadata only."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path

from finder_audit.provenance import stable_digest
from mountain_zebra_label_support import load_source, labels_for_events, PLAN_SHA

BASE = "https://storage.googleapis.com/public-datasets-lila/snapshot-safari/MTZ/MTZ_public/"
GAP = 86400


def order(event):
    return hashlib.sha256(("mtz-pilot-v1:"+event).encode("utf-8")).hexdigest(),event


def select(rows,labels):
    cutoffs={}
    for r in rows:
        if r["split"]=="test" and r["clock_id"]:
            domain=r["group"],r["clock_id"]
            start=int(r["start_seconds"])
            cutoffs[domain]=min(cutoffs.get(domain,start),start)
    far,near,test=defaultdict(list),defaultdict(list),defaultdict(list)
    for r in rows:
        event=r["event_id"]
        label=labels[event]
        if not r["clock_id"] or not label:
            continue
        domain=r["group"],r["clock_id"]
        key=domain+(label,)
        if r["split"]=="test":
            test[key].append(event)
        elif r["split"]=="train" and domain in cutoffs:
            delta=cutoffs[domain]-int(r["end_seconds"])
            if delta>GAP:
                far[key].append(event)
            elif delta>0:
                near[key].append(event)
    eligible=defaultdict(list)
    for key,values in test.items():
        if len(values)>=5 and len(far[key])>=10:
            eligible[key[:2]].append(key[-1])
    pairs=defaultdict(list)
    for domain,classes in eligible.items():
        for pair in combinations(sorted(classes),2):
            pairs[pair].append(domain)
    qualifying=[]
    for pair,domains in pairs.items():
        if len(domains)<2:
            continue
        keys=[d+(label,) for d in sorted(domains) for label in pair]
        removed=sum(len(near[key]) for key in keys)
        if removed:
            count=sum(len(test[key]) for key in keys)
            qualifying.append((pair,keys,count,len(domains),removed))
    if not qualifying:
        raise ValueError("No qualifying pair")
    pair,keys,_,domain_count,_=min(qualifying,key=lambda q:(-q[2],-q[3],-q[4],q[0]))
    n=min(20,*(len(far[key]) for key in keys))
    if n<10:
        raise AssertionError("Training support changed")
    selection={}
    per_stratum=[]
    for ordinal,key in enumerate(keys,1):
        base=sorted(far[key],key=order)[:n]
        replacement=sorted(near[key],key=order)[:min(n//2,len(near[key]))]
        replaced=len(replacement)
        shared=base[:n-replaced]
        far_only=base[n-replaced:]
        for event,role in [(x,"shared") for x in shared]+[(x,"far_only") for x in far_only]+[(x,"near_only") for x in replacement]+[(x,"test") for x in sorted(test[key],key=order)]:
            if event in selection:
                raise ValueError("Event reused across strata or roles")
            selection[event]=(ordinal,role)
        per_stratum.append({"stratum":ordinal,"far_train":n,"near_train":n,"shared":len(shared),
                            "near_replacements":replaced,"test":len(test[key])})
    if not sum(s["near_replacements"] for s in per_stratum):
        raise AssertionError("No replacement")
    screen={"domains_with_at_least_two_eligible_labels":sum(len(v)>=2 for v in eligible.values()),
        "qualifying_label_pairs":len(qualifying),"maximum_eligible_domains":max(q[3] for q in qualifying),
        "maximum_known_test_events":max(q[2] for q in qualifying),
        "maximum_removed_train_events":max(q[4] for q in qualifying)}
    return selection,per_stratum,screen,pair,keys,domain_count


def prepare(archive,plan,output):
    if hashlib.sha256(plan.read_bytes()).hexdigest()!=PLAN_SHA:
        raise ValueError("Locked plan differs")
    events,ann,categories=load_source(archive)
    labels,_=labels_for_events(events,ann,categories)
    with plan.open(newline="",encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=len(events) or {r["event_id"] for r in rows}!=set(events):
        raise ValueError("Plan membership differs")
    selection,strata,screen,pair,keys,domain_count=select(rows,labels)
    expected=json.loads((Path(__file__).parent/"MOUNTAIN_ZEBRA_LABEL_METRICS.json").read_text())
    if screen!=expected["pilot_screen"]:
        raise ValueError("Pinned feasibility screen differs")
    selected=[]
    filenames=set()
    for event,(ordinal,role) in sorted(selection.items(),key=lambda item:(item[1][0],item[1][1],order(item[0]))):
        frames=[]
        for f in sorted(events[event],key=lambda x:x["frame_num"]):
            name=f["file_name"]
            if (not isinstance(name,str) or not name or name.startswith("/") or "\\" in name
                    or any(part in ("",".","..") for part in name.split("/")) or name in filenames
                    or not name.lower().endswith((".jpg",".jpeg"))):
                raise ValueError("Invalid or reused selected source path")
            filenames.add(name)
            frames.append({k:f[k] for k in ("file_name","width","height","frame_num")})
        selected.append({"event":event,"stratum":ordinal,"domain_ordinal":sorted({k[:2] for k in keys}).index(keys[ordinal-1][:2])+1,
                         "label_ordinal":pair.index(labels[event])+1,"role":role,"frames":frames})
    if len(filenames)>400:
        raise ValueError("Selected frame budget exceeded")
    output.mkdir(parents=True,exist_ok=False)
    (output/"selection.json").write_text(json.dumps(selected,indent=2)+"\n",encoding="utf-8")
    counts=Counter(e["role"] for e in selected)
    result={"source_plan_sha256":PLAN_SHA,"selection_sha256":stable_digest(selected),
            "selection_file_sha256":hashlib.sha256((output/"selection.json").read_bytes()).hexdigest(),
            "qualifying_pairs":screen["qualifying_label_pairs"],"selected_domains":domain_count,
            "selected_labels":2,"unique_events":len(selected),"unique_frames":len(filenames),
            "shared_train_events":counts["shared"],"far_only_train_events":counts["far_only"],
            "near_only_train_events":counts["near_only"],"per_arm_train_events":counts["shared"]+counts["far_only"],
            "fixed_test_events":counts["test"],"strata":strata}
    (output/"selection-aggregate.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--plan",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();prepare(a.archive,a.plan,a.output)
