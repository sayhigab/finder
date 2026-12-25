"""Strict local file contract for sequence-level prediction evaluation."""
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
import json
from pathlib import Path

from .model_adapters import _unique_keys
from .sequence_prediction import MAX_CLASSES, MAX_FRAMES_PER_EVENT, pool_event_probabilities, sequence_prediction_metrics, _scores
from .microscopy_sites import SPLITS

MAX_BYTES=64*1024**2
MAX_EVENTS=20_000
MAX_FRAMES=100_000
MAX_SCORE_CELLS=2_000_000
MAX_CONTRACT_BYTES=64*1024
EVENT_FIELDS=("event_id","group","split","label")
FRAME_FIELDS=("frame_id","event_id")
SCORE_FIELDS=("frame_id","probabilities")


def _text(v,limit=256):
    return (isinstance(v,str) and v and len(v)<=limit and v.strip()==v
            and not any(ord(c)<32 or ord(c)==127 for c in v))


def _rows(path,fields,limit):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("Sequence input exceeds 64 MiB")
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(fields):raise ValueError("Sequence input requires exact documented columns")
    def iterator():
        for index,row in enumerate(reader,1):
            if index>limit:raise ValueError("Sequence input row budget exceeded")
            if None in row or any(not _text(v,100_000 if k=="probabilities" else 256) for k,v in row.items()):
                raise ValueError("Malformed sequence input row")
            yield tuple(row[k] for k in fields)
    return hashlib.sha256(raw).hexdigest(),iterator()


def _class_order(path):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_CONTRACT_BYTES+1)
    if len(raw)>MAX_CONTRACT_BYTES:raise ValueError("Class order exceeds 64 KiB")
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=_unique_keys)
    if (not isinstance(data,dict) or set(data)!={"schema_version","labels"}
            or type(data["schema_version"]) is not int or data["schema_version"]!=1):
        raise ValueError("Expected version 1 class order contract")
    labels=data["labels"]
    if (not isinstance(labels,list) or not 2<=len(labels)<=MAX_CLASSES or any(not _text(v) for v in labels)
            or len(set(labels))!=len(labels)):
        raise ValueError("Expected an ordered list of unique nonempty class labels")
    return hashlib.sha256(raw).hexdigest(),labels


def _reject_constant(value):
    raise ValueError("Nonfinite JSON probability")


def load_sequence_plan(events_path,frames_path,class_order_path):
    order_hash,labels=_class_order(class_order_path)
    class_index={label:i for i,label in enumerate(labels)}
    n=len(labels)
    events_hash,event_rows=_rows(events_path,EVENT_FIELDS,MAX_EVENTS)
    frames_hash,frame_rows=_rows(frames_path,FRAME_FIELDS,MAX_FRAMES)
    events={}
    for event,group,split,label in event_rows:
        if event in events:raise ValueError("Duplicate event ID; an event must have one split and one label")
        if split not in SPLITS or label not in class_index:raise ValueError("Unknown split or event label")
        events[event]=(group,split,class_index[label])
    if not events or not any(v[1]=="train" for v in events.values()) or not any(v[1]=="test" for v in events.values()):
        raise ValueError("Declared train and test events are required")
    frames={}
    members=defaultdict(list)
    for frame,event in frame_rows:
        if frame in frames or event not in events:
            raise ValueError("Duplicate frame ID or frame not bound to a declared event")
        if len(members[event])>=MAX_FRAMES_PER_EVENT:raise ValueError("Event frame budget exceeded")
        if (len(frames)+1)*n>MAX_SCORE_CELLS:raise ValueError("Probability cell budget exceeded")
        members[event].append(frame)
        frames[frame]=event
    if set(members)!=set(events):raise ValueError("Every declared event needs at least one frame")
    return events,frames,members,n,{"metadata":events_hash,"frames":frames_hash,"class_order":order_hash}


def load_sequence_probabilities(scores_path,frames,n):
    score_hash,score_rows=_rows(scores_path,SCORE_FIELDS,MAX_FRAMES)
    scores={}
    for frame,value in score_rows:
        if frame not in frames or frame in scores:raise ValueError("Unexpected or repeated frame prediction")
        p=json.loads(value,parse_constant=_reject_constant)
        if (not isinstance(p,list) or len(p)!=n or any(type(x) not in (int,float) for x in p)):
            raise ValueError("Frame probabilities must be a numeric array in the declared class order")
        scores[frame]=_scores(p,n)
    if len(scores)!=len(frames):raise ValueError("Missing declared frame predictions; no partial-event evaluation")
    return scores,score_hash


def pool_declared_events(events,members,scores,n):
    # Stable order means arbitrary CSV row ordering cannot alter pooling.
    for event,(group,split,label) in sorted(events.items()):
        expected=sorted(members[event])
        p=pool_event_probabilities(expected,{k:scores[k] for k in expected},n)
        yield event,group,split,label,p


def audit_sequence_scores(events_path,frames_path,scores_path,class_order_path,seed=42,*,calibration=False):
    events,frames,members,n,source=load_sequence_plan(events_path,frames_path,class_order_path)
    scores,score_hash=load_sequence_probabilities(scores_path,frames,n)
    train_groups={g for g,s,l in events.values() if s=="train"}
    train_labels={l for g,s,l in events.values() if s=="train"}
    groups=defaultdict(set)
    scope=defaultdict(list)
    frame_counts=Counter()
    quality=defaultdict(list) if calibration else None
    if calibration:
        from .calibration import event_probability_quality, summarize_probability_quality
    # Stable order means arbitrary CSV row ordering cannot alter pooling or resampling.
    for event,group,split,label,p in pool_declared_events(events,members,scores,n):
        groups[group].add(split)
        expected=members[event]
        row=(group,event,label,p)
        scopes=[split]
        if split!="train":scopes.append(split+("_known_groups" if group in train_groups else "_new_groups"))
        evidence=event_probability_quality(label,p,n) if calibration else None
        for key in scopes:
            if calibration: quality[key].append(evidence)
            scope[key].append(row)
            frame_counts[key]+=len(expected)
    keys=("train","validation","test","validation_known_groups","validation_new_groups","test_known_groups","test_new_groups")
    by_scope={}
    for key in keys:
        rows=scope[key]
        metric=sequence_prediction_metrics(rows,n,seed)
        metric["frame_records"]=frame_counts[key]
        metric["labels_absent_from_train"]=len({r[2] for r in rows}-train_labels)
        if calibration: metric["calibration"]=summarize_probability_quality(quality[key])
        by_scope[key]=metric
    hist=Counter(len(v) for v in members.values())
    return {"schema_version":1,"dataset_format":"Sequence prediction scores","scope":"declared_event_labels_mean_frame_probabilities",
            "source_sha256":{"metadata":source["metadata"],"frames":source["frames"],"scores":score_hash,"class_order":source["class_order"]},
            "counts":{"event_records":len(events),"frame_records":len(frames),"camera_groups":len(groups),
                      "configured_class_count":n,"multi_frame_events":sum(k>1 for k in map(len,members.values())),
                      "cross_split_groups":sum(len(s)>1 for s in groups.values()),
                      "train_validation_groups":sum({"train","validation"}<=s for s in groups.values()),
                      "train_test_groups":sum({"train","test"}<=s for s in groups.values()),
                      "validation_test_groups":sum({"validation","test"}<=s for s in groups.values())},
            "frames_per_event_histogram":[{"frames":k,"events":hist[k]} for k in sorted(hist)],
            "metrics_by_scope":by_scope,
            "limitations":["Each label belongs only to its declared event; no frame-level ground truth, accuracy or animal presence is inferred.",
                           "Mean probabilities use every declared frame exactly once. This is not mean-feature pooling or a temporal model.",
                           "Known and new groups are relative to the supplied train event groups, not verified physical cameras or model training history.",
                           "Group sharing and class coverage are measured using declared identifiers only. The tool does not inspect image content, model execution, or pretraining overlap.",
                           "Intervals are descriptive hierarchical resampling, not proof of independence or causal shortcut learning. Empty scopes have no measured accuracy.",
                           "No event, frame, group, label strings or individual predictions are exported; numeric class indices follow the exact hashed order contract."]}
