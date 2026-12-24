"""Independent reference check on the previously locked Karoo frame scores."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score

HERE=Path(__file__).resolve().parent


def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify(directory):
    a=directory/"private-score-inputs"/"raw_pixels"
    b=directory/"private-score-inputs"/"resnet50_frozen"
    for f in ("events.csv","frames.csv","classes.json"):
        if (a/f).read_bytes()!=(b/f).read_bytes():
            raise ValueError("Shared exported contract differs")
    prior_a=json.loads((HERE/"KAROO_SEQUENCE_SCORE_RAW_METRICS.json").read_text())
    prior_b=json.loads((HERE/"KAROO_SEQUENCE_SCORE_RESNET_METRICS.json").read_text())
    for model,prior in ((a,prior_a),(b,prior_b)):
        expected={key:hashlib.sha256((model/f).read_bytes()).hexdigest()
                  for key,f in (("metadata","events.csv"),("frames","frames.csv"),
                                ("scores","scores.csv"),("class_order","classes.json"))}
        if expected!=prior["source_sha256"]:
            raise ValueError("Previously verified source probabilities differ")
    report_path=directory/"paired-sequence"/"paired_sequence_scores.json"
    report=json.loads(report_path.read_text())
    expected={**prior_a["source_sha256"],"first_scores":prior_a["source_sha256"]["scores"],
              "second_scores":prior_b["source_sha256"]["scores"]}
    del expected["scores"]
    assert report["source_sha256"]==expected
    events=read_csv(a/"events.csv")
    mapping={r["frame_id"]:r["event_id"] for r in read_csv(a/"frames.csv")}
    class_order=json.loads((a/"classes.json").read_text())["labels"]
    groups={r["group"] for r in events if r["split"]=="train"}
    tops=[];ties=[]
    for model in (a,b):
        by=defaultdict(list)
        for row in read_csv(model/"scores.csv"):
            by[mapping[row["frame_id"]]].append(json.loads(row["probabilities"]))
        vectors={key:np.mean(v,axis=0) for key,v in by.items()}
        tops.append({key:int(np.argmax(v)) for key,v in vectors.items()})
        ties.append({key:int(np.count_nonzero(v==v.max())>1) for key,v in vectors.items()})
    summaries={}
    for scope in ("test","test_known_groups","test_new_groups"):
        rows=[r for r in events if r["split"]=="test" and
              (scope=="test" or (r["group"] in groups)==(scope=="test_known_groups"))]
        ids=[r["event_id"] for r in rows]
        actual=np.array([class_order.index(r["label"]) for r in rows])
        p,q=(np.array([top[e] for e in ids]) for top in tops)
        x,y=p==actual,q==actual
        scope_report=report["metrics_by_scope"][scope]
        r=scope_report["paired_test"]
        assert scope_report["event_records"]==len(rows)
        assert scope_report["frame_records"]==sum(v in set(ids) for v in mapping.values())
        assert scope_report["first_top_ties"]==sum(ties[0][e] for e in ids)
        assert scope_report["second_top_ties"]==sum(ties[1][e] for e in ids)
        assert scope_report["prediction_disagreements"]==int((p!=q).sum())
        assert r["both_correct"]==int((x&y).sum())
        assert r["first_only_correct"]==int((x&~y).sum())
        assert r["second_only_correct"]==int((~x&y).sum())
        assert r["both_incorrect"]==int((~x&~y).sum())
        for prefix,pred,prior in (("first",p,prior_a),("second",q,prior_b)):
            np.testing.assert_allclose(r[prefix+"_accuracy"],accuracy_score(actual,pred),rtol=0,atol=1e-12)
            np.testing.assert_allclose(r[prefix+"_accuracy"],prior["metrics_by_scope"][scope]["event_accuracy"],rtol=0,atol=1e-12)
            assigned=np.array([v["group"] for v in rows])
            np.testing.assert_allclose(r[prefix+"_macro_stratum_accuracy"],np.mean([
                accuracy_score(actual[assigned==g],pred[assigned==g]) for g in sorted(set(assigned))]),rtol=0,atol=1e-12)
        summaries[scope]={"events":len(rows),"both_correct":r["both_correct"],"first_only_correct":r["first_only_correct"],
                          "second_only_correct":r["second_only_correct"],"both_incorrect":r["both_incorrect"],
                          "prediction_disagreements":scope_report["prediction_disagreements"]}
    for artifact in (report_path,directory/"paired-sequence"/"report.html",directory/"paired-sequence-en"/"report.html"):
        text=artifact.read_text(encoding="utf-8")
        for row in events:
            assert all(row[k] not in text for k in ("event_id","group","label"))
        for frame in mapping:
            assert frame not in text
    print(json.dumps({"source_hashes_match_both_prior_reports":True,"independent_scope_metrics_agree":True,
                      "aggregate_sha256":hashlib.sha256(report_path.read_bytes()).hexdigest(),
                      "metrics":summaries},indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    a=p.parse_args();verify(a.directory)
