"""Offline independent verification of the locked Karoo score-file audit."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix


def verify(directory,prior):
    old=json.loads(prior.read_text())
    result={}
    for name in ("raw_pixels","resnet50_frozen"):
        path=directory/f"score-{name}"/"sequence_scores.json"
        report=json.loads(path.read_text())
        m=report["metrics_by_scope"]
        for scope,previous in (("train","train"),("test_known_groups","seen_test"),("test_new_groups","heldout_test")):
            prior_metrics=old["models"][name][previous]["alternative_mean_frame_probabilities"]
            assert all(m[scope][k]==v for k,v in prior_metrics.items()),(name,scope)
        assert report["counts"]=={"event_records":80,"frame_records":240,"camera_groups":10,
            "configured_class_count":2,"multi_frame_events":80,"cross_split_groups":5,
            "train_validation_groups":0,"train_test_groups":5,"validation_test_groups":0}
        inputs=directory/"private-score-inputs"/name
        expected_hashes={key:hashlib.sha256((inputs/file).read_bytes()).hexdigest()
                         for key,file in (("metadata","events.csv"),("frames","frames.csv"),("scores","scores.csv"),("class_order","classes.json"))}
        assert report["source_sha256"]==expected_hashes
        with (inputs/"events.csv").open(newline="",encoding="utf-8") as f:events=list(csv.DictReader(f))
        with (inputs/"frames.csv").open(newline="",encoding="utf-8") as f:
            mapping={r["frame_id"]:r["event_id"] for r in csv.DictReader(f)}
        scores=defaultdict(list)
        with (inputs/"scores.csv").open(newline="",encoding="utf-8") as f:
            for r in csv.DictReader(f):scores[mapping[r["frame_id"]]].append(json.loads(r["probabilities"]))
        labels=json.loads((inputs/"classes.json").read_text())["labels"]
        groups={r["group"] for r in events if r["split"]=="train"}
        for scope in ("train","test","test_known_groups","test_new_groups"):
            rows=[r for r in events if (r["split"]==scope if scope in ("train","test") else
                   r["split"]=="test" and (r["group"] in groups)==(scope=="test_known_groups"))]
            truth=[labels.index(r["label"]) for r in rows]
            pred=[int(np.argmax(np.mean(scores[r["event_id"]],axis=0))) for r in rows]
            assert m[scope]["event_records"]==len(rows)
            np.testing.assert_allclose(m[scope]["event_accuracy"],accuracy_score(truth,pred),rtol=0,atol=1e-12)
            np.testing.assert_allclose(m[scope]["macro_f1"],f1_score(truth,pred,labels=sorted(set(truth)),average="macro"),rtol=0,atol=1e-12)
            matrix=np.zeros((2,2),int)
            for c in m[scope]["confusion_cells"]:matrix[c["actual_index"],c["predicted_index"]]=c["events"]
            np.testing.assert_array_equal(matrix,confusion_matrix(truth,pred,labels=[0,1]))
            by=defaultdict(list)
            for r,t,q in zip(rows,truth,pred):by[r["group"]].append(t==q)
            np.testing.assert_allclose(m[scope]["equal_camera_event_accuracy"],np.mean([np.mean(v) for v in by.values()]),rtol=0,atol=1e-12)
        assert not any(m[s]["event_records"] for s in ("validation","validation_known_groups","validation_new_groups"))
        for artifact in (path,directory/f"score-{name}"/"report.html",directory/f"report-{name}-en"/"report.html"):
            string=artifact.read_text(encoding="utf-8")
            for r in events:
                assert all(r[k] not in string for k in ("event_id","group","label"))
            for frame in mapping:assert frame not in string
        result[name]={"prior_scopes_match":3,"independent_scopes_match":4,
                      "aggregate_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                      "test_known":m["test_known_groups"]["event_accuracy"],
                      "test_new":m["test_new_groups"]["event_accuracy"],"test_total":m["test"]["event_accuracy"]}
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",required=True,type=Path)
    p.add_argument("--prior",type=Path,default=Path(__file__).with_name("KAROO_EVENT_METRICS.json"))
    a=p.parse_args();verify(a.directory,a.prior)
