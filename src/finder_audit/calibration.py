"""Descriptive probability diagnostics on complete, pooled event predictions."""
from bisect import bisect_right
import math
import numpy as np

from .sequence_prediction import MAX_CLASSES, MAX_EVENTS, _scores

# Fixed equal-width bins: [0,.1), ... [.9,1], not fitted to the evaluation data.
BIN_EDGES = tuple(i / 10 for i in range(11))


def event_probability_quality(label, values, class_count):
    """Validate and reduce one full distribution to anonymous scalar evidence."""
    if type(class_count) is not int or not 2 <= class_count <= MAX_CLASSES:
        raise ValueError("Expected 2–4096 classes")
    if type(label) is not int or not 0 <= label < class_count:
        raise ValueError("Ground-truth event class index out of bounds")
    p = _scores(values, class_count)
    # The input contract tolerates 1e-6 sum error. Normalize only for these
    # probability metrics, retaining the declared order and exact top ties.
    top = int(np.argmax(p))
    p /= math.fsum(p)
    confidence = float(p[top])
    truth = float(p[label])
    residual = p.copy()
    residual[label] -= 1
    return confidence, int(top == label), math.fsum(float(x)**2 for x in residual), (
        -math.log(truth) if truth > 0 else None
    )


def summarize_probability_quality(observations):
    """Aggregate once per event. Empty scopes have no measured probability quality."""
    bins = [[] for _ in range(10)]
    rows = []
    for row in observations:
        if len(rows) >= MAX_EVENTS:
            raise ValueError("Event metric budget exceeded")
        confidence, correct, brier, nll = row
        bins[min(9, bisect_right(BIN_EDGES, confidence) - 1)].append((confidence, correct))
        rows.append(row)
    if not rows:
        return None
    count = len(rows)
    result_bins = []
    for i, bucket in enumerate(bins):
        size = len(bucket)
        result_bins.append({
            "lower": BIN_EDGES[i], "upper": BIN_EDGES[i + 1], "events": size,
            "mean_confidence": math.fsum(x[0] for x in bucket) / size if size else None,
            "accuracy": math.fsum(x[1] for x in bucket) / size if size else None,
        })
    confidence = math.fsum(x[0] for x in rows) / count
    accuracy = math.fsum(x[1] for x in rows) / count
    zero = sum(x[3] is None for x in rows)
    return {
        "events": count,
        "mean_confidence": confidence,
        "accuracy": accuracy,
        "confidence_minus_accuracy": confidence - accuracy,
        "multiclass_brier": math.fsum(x[2] for x in rows) / count,
        # True zero mass has infinite log loss: report null with explicit count,
        # never silently clip, exclude events, or serialize Infinity.
        "mean_negative_log_likelihood": None if zero else math.fsum(x[3] for x in rows) / count,
        "zero_true_probability_events": zero,
        "top_label_ece": math.fsum(
            b["events"] * abs(b["mean_confidence"] - b["accuracy"])
            for b in result_bins if b["events"]
        ) / count,
        "confidence_bins": result_bins,
    }


def paired_probability_quality(first, second):
    """Same declared events, equal weight per event; differences are descriptive."""
    a = summarize_probability_quality(first)
    b = summarize_probability_quality(second)
    if a is None and b is None:
        return None
    if a is None or b is None or a["events"] != b["events"]:
        raise ValueError("Probability diagnostics require identical event support")
    fields = ("multiclass_brier", "mean_negative_log_likelihood", "top_label_ece")
    return {
        "first": a, "second": b,
        "second_minus_first": {
            field: b[field] - a[field] if a[field] is not None and b[field] is not None else None
            for field in fields
        },
    }
