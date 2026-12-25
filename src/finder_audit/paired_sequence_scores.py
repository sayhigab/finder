"""Paired complete frame-probability exports evaluated on fixed whole events."""
from collections import defaultdict
import numpy as np

from .paired_event_accuracy import paired_event_accuracy
from .sequence_scores import load_sequence_plan, load_sequence_probabilities, pool_declared_events

SCOPES=("test","test_known_groups","test_new_groups")
MAX_TEST_GROUPS=1000


def _top_predictions(events,members,frames,n,path,calibration=False):
    scores,digest=load_sequence_probabilities(path,frames,n)
    result={}
    quality={} if calibration else None
    if calibration:
        from .calibration import event_probability_quality
    for event,group,split,label,p in pool_declared_events(events,members,scores,n):
        if split=="test":
            top=int(np.argmax(p))
            result[event]=(top,int(np.count_nonzero(p==p[top])>1))
            if calibration: quality[event]=event_probability_quality(label,p,n)
    return result,digest,quality


def audit_paired_sequence_scores(metadata,frames_path,first_path,second_path,class_order,*,class_support=False,calibration=False):
    events,frames,members,n,source=load_sequence_plan(metadata,frames_path,class_order)
    if len({group for group,split,label in events.values() if split=="test"})>MAX_TEST_GROUPS:
        raise ValueError("Paired sequence report exceeds 1,000 declared test groups")
    first,first_hash,first_quality=_top_predictions(events,members,frames,n,first_path,calibration)
    second,second_hash,second_quality=_top_predictions(events,members,frames,n,second_path,calibration)
    train_groups={g for g,s,l in events.values() if s=="train"}
    train_labels={l for g,s,l in events.values() if s=="train"}
    scopes=defaultdict(list)
    for event,(group,split,label) in sorted(events.items()):
        if split!="test":
            continue
        row=(event,group,str(label),str(first[event][0]),str(second[event][0]))
        scopes["test"].append(row)
        scopes["test_known_groups" if group in train_groups else "test_new_groups"].append(row)
    by_scope={}
    for scope in SCOPES:
        rows=scopes[scope]
        by_scope[scope]={
            "event_records":len(rows),"frame_records":sum(len(members[r[0]]) for r in rows),
            "camera_groups":len({r[1] for r in rows}),
            "labels_absent_from_train":len({events[r[0]][2] for r in rows}-train_labels),
            "first_top_ties":sum(first[r[0]][1] for r in rows),
            "second_top_ties":sum(second[r[0]][1] for r in rows),
            "prediction_disagreements":sum(r[3]!=r[4] for r in rows),
            "paired_test":paired_event_accuracy(rows) if rows else None,
        }
        if calibration:
            from .calibration import paired_probability_quality
            by_scope[scope]["calibration"]=paired_probability_quality(
                (first_quality[r[0]] for r in rows),(second_quality[r[0]] for r in rows))
        if class_support:
            from .paired_class_support import paired_class_support
            # Fixed-width indices preserve declared class order in the shared helper.
            by_scope[scope]["class_support"]=paired_class_support(
                (y.zfill(4), a.zfill(4), b.zfill(4))
                for _,_,y,a,b in rows) if rows else None
    return {
        "schema_version":1,"dataset_format":"Paired sequence scores",
        "scope":"fixed_test_events_mean_probabilities_two_complete_score_files",
        "source_sha256":{**source,"first_scores":first_hash,"second_scores":second_hash},
        "counts":{"event_records":len(events),"frame_records":len(frames),
                  "configured_class_count":n,"train_events":sum(s=="train" for g,s,l in events.values()),
                  "multi_frame_events":sum(len(v)>1 for v in members.values()),
                  "test_events":len(scopes["test"])},
        "metrics_by_scope":by_scope,
        "limitations":["Both complete probability exports use exactly the same declared frame membership and ordered class contract. No model execution or frame truth.",
                       "Mean probabilities are pooled once per whole event; exact ties choose the first class in the shared order and are counted.",
                       "Known/new groups refer only to the declared train membership, not independently verified device identity or training history.",
                       "Equal-group averages and paired differences are descriptive, not proof of causal leakage, independence or significance. Empty scopes have no accuracy."],
    }
