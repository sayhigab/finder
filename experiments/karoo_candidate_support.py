"""Reproduce cross-split candidate event support on the frozen Karoo cohort."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from karoo_event_materialize import locked, local_path
from karoo_event_candidate_review import verified_candidates, LOCKED_CLOCK_SHA


def prepare(directory):
    selection,_,_=verified_candidates(directory)
    clock=directory/"temporal"/"locked.csv"
    if hashlib.sha256(clock.read_bytes()).hexdigest()!=LOCKED_CLOCK_SHA:
        raise ValueError("Locked clock differs")
    with clock.open(newline="",encoding="utf-8") as f:
        rows={r["event_id"]:r for r in csv.DictReader(f)}
    # Full raster envelope is required by scan's manifest contract. It is NOT
    # a detected animal box, and the event label is NOT a per-frame truth.
    # Use a fixed placeholder label because no classifier is being evaluated.
    with (directory/"scan-manifest.csv").open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(("image","label","split","group","sequence","x0","y0","x1","y1"))
        for i,e in enumerate(selection):
            for j,frame in enumerate(e["frames"]):
                w.writerow((local_path(directory,i,j).relative_to(directory).as_posix(),"event-frame",
                            "train" if e["split"]=="train" else "test",e["location"],e["event"],
                            0,0,frame["width"],frame["height"]))
    with (directory/"candidate-clock.csv").open("x",newline="",encoding="utf-8") as f:
        w=csv.writer(f);w.writerow(("group","sequence","clock_id","start_seconds","end_seconds"))
        for e in selection:
            r=rows[e["event"]]
            if r["group"]!=e["location"] or r["split"]!=("train" if e["split"]=="train" else "test"):
                raise ValueError("Declared clock membership differs")
            w.writerow((r["group"],r["event_id"],r["clock_id"],r["start_seconds"],r["end_seconds"]))


def check(directory,output):
    reference=json.loads(Path(__file__).with_name("KAROO_CANDIDATE_REVIEW_METRICS.json").read_text())["counts"]["cross_partition"]
    report=json.loads((directory/"support"/"candidate_support.json").read_text())
    assert report["search_complete"] and report["algorithm"]=="dhash64_grayscale"
    assert report["manifest_samples"]==240 and report["declared_events"]==80
    assert report["same_event_frame_pairs"]==0
    for actual,expected in (("frame_pairs","frame_pairs"),("distinct_event_pairs","event_pairs")):
        a,b=report[actual],reference[expected]
        assert a["pairs"]==b["total"]
        assert a["decisions"]["unreviewed"]==a["pairs"]
        assert a["clock_support"]=={"comparable":a["pairs"]}
        assert a["within_threshold"]==[{"threshold_seconds":r["seconds"],"pairs":r["pairs"]} for r in b["within_threshold"]]
    # Preserve deterministic aggregates only; the local run-record hash varies
    # with the new run ID and timestamp. No raw identifiers or reviewed labels.
    aggregate={k:v for k,v in report.items() if k!="source_sha256"}
    with output.open("x",encoding="utf-8") as f:
        f.write(json.dumps(aggregate,indent=2)+"\n")
    print("Prior locked cross-partition frame/event counts and every gap agree")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("prepare","check"))
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    if a.stage=="prepare":prepare(a.directory)
    else:
        if a.output is None:p.error("check requires --output")
        check(a.directory,a.output)
