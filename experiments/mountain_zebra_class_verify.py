"""Verify the opt-in class diagnostic on all locked border prediction pairs."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from sklearn.metrics import recall_score
from finder_audit.metadata_report import load_completed_metadata

HERE=Path(__file__).resolve().parent


def reference(directory, report):
    def read(filename):
        with (directory/filename).open(newline="",encoding="utf-8") as f:
            return list(csv.DictReader(f))
    metadata=read("metadata.csv")
    y=np.array([r["label"] for r in metadata])
    labels=sorted(set(y))
    ids=[r["event_id"] for r in metadata]
    preds=[]
    for side in ("first","second"):
        mapping={r["event_id"]:r["prediction"] for r in read(side+".csv")}
        if set(ids)!=set(mapping) or len(ids)!=len(mapping):
            raise AssertionError("Reference membership differs")
        p=np.array([mapping[i] for i in ids])
        preds.append(p)
        counts=Counter(p)
        reference_recall=recall_score(y,p,labels=labels,average=None,zero_division=0)
        np.testing.assert_allclose(report[side+"_balanced_accuracy"],np.mean(reference_recall),rtol=0,atol=1e-12)
        assert report[side+"_distinct_predictions"]==len(counts)
        assert report[side+"_unpredicted_truth_classes"]==sum(label not in counts for label in labels)
        assert report[side+"_outside_truth_events"]==int((~np.isin(p,labels)).sum())
        assert report[side+"_largest_prediction_share"]==max(counts.values())/len(y)
        assert report[side+"_single_prediction_on_multiclass_truth"]==(len(labels)>1 and len(counts)==1)
        for i,label in enumerate(labels):
            row=report["class_results"][i]
            assert row["ordinal"]==i+1 and row["events"]==int((y==label).sum())
            assert row[side+"_predicted"]==counts[label]
            assert row[side+"_correct"]==int(((y==label)&(p==y)).sum())
            np.testing.assert_allclose(row[side+"_recall"],reference_recall[i],rtol=0,atol=1e-12)
    assert report["truth_classes"]==len(labels)
    assert report["majority_baseline_accuracy"]==max(Counter(y).values())/len(y)
    a,b=(p==y for p in preds)
    for label,row in zip(labels,report["class_results"]):
        mask=y==label
        for key,state in (("both_correct",a&b),("first_only_correct",a&~b),
                          ("second_only_correct",~a&b),("both_incorrect",~a&~b)):
            assert row[key]==int((mask&state).sum())


def verify(directory):
    locked=HERE/"MOUNTAIN_ZEBRA_FOOTER_METRICS.json"
    if (directory/"footer-results.json").read_bytes()!=locked.read_bytes():
        raise ValueError("Original border metrics did not reproduce byte for byte")
    original=json.loads(locked.read_text())
    results={}
    for model,arms in original["results"].items():
        results[model]={}
        for arm,comparisons in arms.items():
            results[model][arm]={}
            for comparison,prior in comparisons.items():
                input_dir=directory/"private-footer-paired-inputs"/model/arm/comparison
                output=directory/"class-reports"/model/arm/comparison
                cmd=[sys.executable,"-m","finder_audit","paired-event-predictions",
                     "--metadata",str(input_dir/"metadata.csv"),"--first",str(input_dir/"first.csv"),
                     "--second",str(input_dir/"second.csv"),"--class-support","--output",str(output),
                     "--report-locale","pt-BR"]
                subprocess.run(cmd,check=True)
                record,result=load_completed_metadata(output)
                expected={k:v for k,v in prior.items() if k!="prediction_disagreements"}
                if result["paired_test"]!=expected:
                    raise AssertionError("Prior paired metrics changed")
                reference(input_dir,result["class_support"])
                results[model][arm][comparison]=result["class_support"]
    report={"original_border_metrics_sha256":hashlib.sha256(locked.read_bytes()).hexdigest(),
            "all_original_paired_metrics_reproduced":True,"comparisons":12,
            "reference":"Independent NumPy counts and sklearn per-class recall",
            "results":results}
    with (directory/"class-verification.json").open("x",encoding="utf-8") as f:
        json.dump(report,f,indent=2);f.write("\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    verify(p.parse_args().directory)
