"""Class-balanced diagnostics for already matched event truth/predictions."""
from collections import Counter, defaultdict
from math import fsum

MAX_CLASSES = 1000
MAX_EVENTS = 100_000
STATES = ("both_correct", "first_only_correct", "second_only_correct", "both_incorrect")


def paired_class_support(rows):
    """Summarize matched (truth, first, second) labels without exposing labels.

    The caller must validate exact event membership before passing triples.
    Out-of-truth predictions count as errors, not an extra truth class.
    Balanced accuracy here is the mean recall over classes present in truth.
    """
    actual = defaultdict(Counter)
    first = Counter()
    second = Counter()
    events = 0
    for y, a, b in rows:
        if any(not isinstance(v, str) or not v for v in (y, a, b)):
            raise ValueError("Explicit nonempty class labels required")
        events += 1
        if events > MAX_EVENTS:
            raise ValueError("Class support exceeds 100,000 events")
        state = STATES[(0 if y == a else 2) + (0 if y == b else 1)]
        actual[y][state] += 1
        if len(actual) > MAX_CLASSES:
            raise ValueError("Class support exceeds 1,000 distinct truth classes")
        first[a] += 1
        second[b] += 1
    if not events:
        raise ValueError("No paired class support events")
    details = []
    for ordinal, label in enumerate(sorted(actual), 1):
        counts = actual[label]
        n = sum(counts.values())
        a = counts["both_correct"] + counts["first_only_correct"]
        b = counts["both_correct"] + counts["second_only_correct"]
        details.append({
            "ordinal": ordinal, "events": n,
            "first_predicted": first[label], "second_predicted": second[label],
            **{k: counts[k] for k in STATES},
            "first_correct": a, "second_correct": b,
            "first_recall": a/n, "second_recall": b/n,
            "recall_difference": (b-a)/n,
        })
    result = {
        "events": events,
        "truth_classes": len(actual),
        "majority_baseline_accuracy": max(r["events"] for r in details)/events,
        "first_balanced_accuracy": fsum(r["first_recall"] for r in details)/len(details),
        "second_balanced_accuracy": fsum(r["second_recall"] for r in details)/len(details),
        "balanced_accuracy_difference": fsum(r["recall_difference"] for r in details)/len(details),
    }
    for name, counts in (("first", first), ("second", second)):
        result.update({
            name+"_distinct_predictions": len(counts),
            name+"_unpredicted_truth_classes": sum(label not in counts for label in actual),
            name+"_outside_truth_events": sum(n for label,n in counts.items() if label not in actual),
            name+"_largest_prediction_share": max(counts.values())/events,
            # Single-class truth is insufficient to infer collapse across classes.
            name+"_single_prediction_on_multiclass_truth": len(actual)>1 and len(counts)==1,
        })
    result["class_results"] = details
    return result
