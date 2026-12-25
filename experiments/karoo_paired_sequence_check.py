"""Independent reference check on the previously locked Karoo frame scores."""
import argparse
from collections import defaultdict
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, recall_score

HERE=Path(__file__).resolve().parent


def read_csv(path):
    with path.open(newline="",encoding="utf-8") as f:
        return list(csv.DictReader(f))


def verify_class_support(actual, p, q, support):
    classes=np.unique(actual)
    assert support["events"]==len(actual)
    assert support["truth_classes"]==len(classes)
    assert len(support["class_results"])==len(classes)
    assert support["majority_baseline_accuracy"]==max(np.unique(actual,return_counts=True)[1])/len(actual)
    vals=[]
    for prefix,pred in (("first",p),("second",q)):
        rec=recall_score(actual,pred,labels=classes,average=None,zero_division=0)
        vals.append(rec)
        np.testing.assert_allclose(support[prefix+"_balanced_accuracy"],rec.mean(),rtol=0,atol=1e-12)
        distinct,counts=np.unique(pred,return_counts=True)
        assert support[prefix+"_distinct_predictions"]==len(distinct)
        assert support[prefix+"_unpredicted_truth_classes"]==len(set(classes)-set(distinct))
        assert support[prefix+"_outside_truth_events"]==int((~np.isin(pred,classes)).sum())
        assert support[prefix+"_largest_prediction_share"]==max(counts)/len(pred)
        assert support[prefix+"_single_prediction_on_multiclass_truth"]==bool(len(classes)>1 and len(distinct)==1)
    np.testing.assert_allclose(support["balanced_accuracy_difference"],(vals[1]-vals[0]).mean(),rtol=0,atol=1e-12)
    for i,(label,row) in enumerate(zip(classes,support["class_results"])):
        mask=actual==label
        x,y=p[mask]==label,q[mask]==label
        assert row["ordinal"]==i+1
        assert row["events"]==int(mask.sum())
        assert row["first_predicted"]==int((p==label).sum())
        assert row["second_predicted"]==int((q==label).sum())
        assert row["both_correct"]==int((x&y).sum())
        assert row["first_only_correct"]==int((x&~y).sum())
        assert row["second_only_correct"]==int((~x&y).sum())
        assert row["both_incorrect"]==int((~x&~y).sum())
        assert row["first_correct"]==int(x.sum())
        assert row["second_correct"]==int(y.sum())
        np.testing.assert_allclose([row["first_recall"],row["second_recall"],row["recall_difference"]],
                                  [vals[0][i],vals[1][i],vals[1][i]-vals[0][i]],rtol=0,atol=1e-12)


def verify(directory, class_support_directory=None):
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
    class_report=None
    if class_support_directory is not None:
        class_path=class_support_directory/"paired_sequence_scores.json"
        class_report=json.loads(class_path.read_text())
        class_supports={k:v.pop("class_support") for k,v in class_report["metrics_by_scope"].items()}
        assert class_report==report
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
        if class_report is not None:
            verify_class_support(actual,p,q,class_supports[scope])
    artifacts=[report_path,directory/"paired-sequence"/"report.html",directory/"paired-sequence-en"/"report.html"]
    if class_report is not None:
        artifacts.extend([class_path,class_support_directory/"report.html",class_support_directory.with_name(class_support_directory.name+"-en")/"report.html"])
    for artifact in artifacts:
        text=artifact.read_text(encoding="utf-8")
        for row in events:
            assert all(row[k] not in text for k in ("event_id","group","label"))
        for frame in mapping:
            assert frame not in text
    verified={"source_hashes_match_both_prior_reports":True,"independent_scope_metrics_agree":True,
              "aggregate_sha256":hashlib.sha256(report_path.read_bytes()).hexdigest(),
              "metrics":summaries}
    if class_report is not None:
        assert report_path.read_bytes()==(HERE/"KAROO_PAIRED_SEQUENCE_METRICS.json").read_bytes()
        verified.update({"original_report_byte_identical":True,"class_support_only_added":True,
                         "independent_class_metrics_agree":True,
                         "class_aggregate_sha256":hashlib.sha256(class_path.read_bytes()).hexdigest(),
                         "class_support_by_scope":class_supports})
    print(json.dumps(verified,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory",type=Path,required=True)
    p.add_argument("--class-support-directory",type=Path)
    a=p.parse_args();verify(a.directory,a.class_support_directory)
