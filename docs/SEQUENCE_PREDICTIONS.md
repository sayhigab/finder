# Evaluate a sequence-level classifier

A sequence label may describe an entire camera-trap encounter even when some
frames do not show the animal. Do not copy the sequence label into every frame
and report frame accuracy. Finder supports a terminal command and a Python API for
event-level evaluation without requiring bounding boxes.

## Terminal workflow

Create these four local files. The event table alone supplies ground truth;
frame membership and scores never contain a ground-truth frame class.

`events.csv`:
```csv
event_id,group,split,label
e1,camera-a,train,class-a
e2,camera-a,train,class-b
e3,camera-a,test,class-a
e4,camera-b,test,class-b
```

`frames.csv`:
```csv
frame_id,event_id
f1,e1
f2,e2
f3,e3
f4,e3
f5,e4
```

`scores.csv` (probabilities are a quoted JSON array):
```csv
frame_id,probabilities
f1,"[0.8,0.2]"
f2,"[0.1,0.9]"
f3,"[0.9,0.1]"
f4,"[0.3,0.7]"
f5,"[0.7,0.3]"
```

`classes.json`:
```json
{"schema_version":1,"labels":["class-a","class-b"]}
```

Run:

```sh
finder-audit sequence-scores --metadata events.csv --frames frames.csv --scores scores.csv --class-order classes.json --output runs/sequence-audit
finder-audit render-metadata-report --run runs/sequence-audit --output runs/sequence-pt --report-locale pt-BR
```

The example has two test events (three test frames), one correct event,
50% event accuracy: the known-group event is correct and the new-group event
is wrong. Neither is a frame-label result. The report provides both
partitions and known/new group scopes relative to *declared train groups*,
not verified training history. No model is executed. The output JSON and
offline HTML contain aggregate counts and fingerprints, not private IDs,
label names or per-frame scores. The sparse confusion cells use zero-based
class indices from the exact hashed class order file.

All CSV columns must match exactly. Event and frame IDs are globally unique
within their respective tables. Every event must have at least one frame;
each frame must map to one declared event and receive exactly one probability
array of the same length/order as the classes JSON. Scores must be finite
numeric probabilities in [0,1] summing to one within 1e-6; no normalization
or dropping missing frames. Train and test events are required, validation
optional. Group overlap is reported, not silently removed. Limits:
64 MiB per CSV, 20,000 events, 100,000 frames, 4,096 frames per event,
4,096 classes, 64 KiB class contract, 2,000,000 total probability cells.
The report distinguishes no support from zero measured accuracy.

## Python API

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

[Snapshot Karoo event-level benchmark](../experiments/KAROO_EVENT_RESULTS.md).

[Verified score-file CLI on the locked benchmark](../experiments/KAROO_SEQUENCE_SCORE_RESULTS.md).

## Compare two frame-probability exports

When both models have predictions for the same declared frames and share
the **same class order**, compare them directly without exporting or
joining individual event predictions:

```sh
finder-audit paired-sequence-scores --metadata events.csv --frames frames.csv --first model-a-scores.csv --second model-b-scores.csv --class-order classes.json --output runs/paired-sequences
```

The metadata, frame membership and class order have exactly the same
contracts as `sequence-scores`. Both probability files must contain
every declared frame, including training and validation frames, exactly
once. Missing, extra, repeated or invalid probabilities in either file
reject the whole run; there is no intersection-only evaluation or
silent normalization. The 64 MiB per CSV, 20,000 event, 100,000 frame,
2 million probability cells **per model**, and 4,096 frame-per-event
bounds remain. The paired report accepts at most 1,000 test groups.

Finder averages complete frame probabilities per whole event in stable
frame-ID order, selects the first class in the shared order in an exact
top-score tie, and counts the ties. It compares the same fixed test
events overall and separately in known/new groups relative to declared
training group membership. Empty scopes have no accuracy. Prediction
disagreements include different wrong predictions, while paired
correctness distinguishes both correct, first only, second only and
both incorrect. The group-weighted mean weights each declared group
equally. These counts are descriptive, not a significance test or proof
of independence or causality. No frame-level truth is inferred.

Add `--class-support` to the paired command for per-scope anonymous
class recall, balanced accuracy (mean recall over classes present in that
scope's truth), majority baseline and prediction concentration. A
prediction outside that scope's truth counts as an error. Empty scopes
have JSON `null` class support; class ordinals are local to each scope
in shared class order, not persistent identities. Do not align ordinals
or compare balanced accuracy across scopes with different truth classes.
The option uses the already pooled fixed events and changes neither
their predictions nor the other reported metrics.

Outputs: `paired_sequence_scores.json`, `report.html`, `run.json`.
Only aggregate numbers, anonymous group ordinals and source hashes are
exported. Review small-cell aggregates before sharing. Re-render with
`finder-audit render-metadata-report --run runs/paired-sequences --output runs/paired-sequences-pt --report-locale pt-BR`.
For already pooled event predictions, use
[paired-event-predictions](PAIRED_EVENT_PREDICTIONS.md).

The [locked Karoo paired CLI verification](../experiments/KAROO_PAIRED_SEQUENCE_RESULTS.md)
reproduced the original score exports for 240 frames, compared 50 test
events and rejected an incomplete second export.
