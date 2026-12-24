"""Event-level prediction metrics without inventing frame ground truth."""
from collections import defaultdict
import math
from itertools import islice
import numpy as np
from .event_support import event_summary

MAX_CLASSES=4096
MAX_FRAMES_PER_EVENT=4096
MAX_EVENTS=100_000


def _scores(values, n):
    array=np.asarray(values)
    if array.ndim!=1 or array.shape!=(n,) or array.dtype.kind not in "iuf":
        raise ValueError("Expected numeric probability vector of declared class count")
    p=array.astype(np.float64)
    if not np.isfinite(p).all() or np.any(p<0) or np.any(p>1) or abs(math.fsum(p)-1)>1e-6:
        raise ValueError("Invalid probability distribution")
    return p


def pool_event_probabilities(expected_frames, frame_scores, class_count):
    """Mean complete frame probability vectors, retaining no frame labels.

    The caller declares a complete list of frame IDs for one event; scores
    must have exactly that key set. Class indices share an explicit order.
    """
    if type(class_count) is not int or not 2<=class_count<=MAX_CLASSES:
        raise ValueError("Expected 2–4096 classes")
    expected=list(islice(expected_frames,MAX_FRAMES_PER_EVENT+1))
    if (not 1<=len(expected)<=MAX_FRAMES_PER_EVENT or any(not isinstance(k,str) or not k for k in expected)
            or len(set(expected))!=len(expected)):
        raise ValueError("Empty, repeated or too many declared frames")
    if len(frame_scores)!=len(expected) or set(frame_scores)!=set(expected):
        raise ValueError("Frame probability scores must cover the exact declared event")
    return np.mean([_scores(frame_scores[k],class_count) for k in expected],axis=0)


def sequence_prediction_metrics(events,class_count,seed=42):
    """Evaluate one distribution per explicit labeled event.

    events yields (camera_or_group, event_id, true_class_index, probabilities).
    IDs and individual predictions do not appear in the aggregate. No frame
    agreement or accuracy is computed. Macro-F1 uses labels present in truth.
    """
    if type(class_count) is not int or not 2<=class_count<=MAX_CLASSES:
        raise ValueError("Expected 2–4096 classes")
    seen=set(); counts=defaultdict(int); observations=[]; ties=0
    for group,event,label,values in events:
        if len(observations)>=MAX_EVENTS:raise ValueError("Event metric budget exceeded")
        if not all(isinstance(x,str) and x for x in (group,event)) or event in seen:
            raise ValueError("An event ID must be globally unique and nonempty")
        if type(label) is not int or not 0<=label<class_count:
            raise ValueError("Ground-truth event class index out of bounds")
        seen.add(event)
        scores=_scores(values,class_count)
        top=int(np.argmax(scores));ties+=int(np.count_nonzero(scores==scores[top])>1)
        counts[label,top]+=1
        observations.append((group,event,label,int(label==top)))
    # Sparse confusion cells avoid an O(K^2) matrix at the class-count limit.
    rows=defaultdict(int);cols=defaultdict(int)
    for (actual,predicted),n in counts.items():
        rows[actual]+=n;cols[predicted]+=n
    f1=[2*counts.get((i,i),0)/(rows[i]+cols[i]) for i in sorted(rows)]
    balanced=event_summary(observations,seed)
    assert balanced["n_images"]==balanced["n_events"]
    return {"event_records":len(observations),"camera_groups":balanced["n_groups"],
            "configured_class_count":class_count,"classes_in_truth":len(rows),
            "correct_events":sum(n for (a,p),n in counts.items() if a==p),
            "event_accuracy":balanced["equal_event_mean"],"macro_f1":float(np.mean(f1)) if f1 else None,
            "equal_camera_event_accuracy":balanced["equal_camera_event_mean"],
            "hierarchical_bootstrap_95":balanced["hierarchical_bootstrap_95"],
            "interval_unavailable_reason":balanced["interval_unavailable_reason"],"top_score_ties":ties,
            "confusion_cells":[{"actual_index":a,"predicted_index":p,"events":n} for (a,p),n in sorted(counts.items())]}
