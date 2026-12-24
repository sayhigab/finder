# Evaluate a sequence-level classifier

A sequence label may describe an entire camera-trap encounter even when some
frames do not show the animal. Do not copy the sequence label into every frame
and report frame accuracy. The Python API supports a separate event-level
evaluation without requiring bounding boxes.

```python
from finder_audit.sequence_prediction import (
    pool_event_probabilities, sequence_prediction_metrics,
)

# Class indices follow an explicit, stable class order.
# Every frame has predictions, not a ground-truth frame species.
scores = pool_event_probabilities(
    ["frame-1", "frame-2", "frame-3"],
    {"frame-1": [0.8, 0.2], "frame-2": [0.6, 0.4], "frame-3": [0.1, 0.9]},
    class_count=2,
)
result = sequence_prediction_metrics(
    [("camera-a", "event-a", 0, scores)],
    class_count=2,
)
```

The pooling function requires exact coverage of an explicitly declared frame
list; no repeated IDs, missing predictions, guessed classes, or silent
frame removal. Each score vector must be a finite probability distribution
in the same class order. The result is one mean frame-probability
distribution. A model that provides an event distribution directly can
bypass pooling. Pooling features before classification and pooling class
probabilities need not give the same prediction; document and fix the rule
before evaluation.

The metrics function accepts one probability distribution, one declared
ground-truth class index and one unique event ID per event. It reports
event accuracy, macro-F1 over classes in observed truth, sparse confusion
cells, equal-camera event accuracy and descriptive hierarchical bootstrap
interval when supported (at least five camera groups and sufficient budget).
Tied scores select the first declared class index and ties are counted.
Empty input reports no measured accuracy. Class indices, counts and
aggregate metrics are returned; no IDs or individual predictions.
The caller is responsible for validating event identity, membership and
split separation against source metadata. The API does not decode images or
establish ground truth, data independence or causal importance.

[Snapshot Karoo event-level protocol](../experiments/KAROO_EVENT_PROTOCOL.md).
