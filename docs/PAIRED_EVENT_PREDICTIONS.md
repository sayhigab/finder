# Compare two predictions on the same events

Use `finder-audit paired-event-predictions` to compare two already
produced **event-level** classifications on a fixed test set. No
classifier, images, probability vectors or training are required.
For frame probabilities that first need to be pooled, see
[sequence predictions](SEQUENCE_PREDICTIONS.md).

Declare the test truth and the two prediction exports separately so a
missing result cannot silently shrink the test set. Exact CSV columns:

```csv
event_id,stratum,label
event-a,camera-1,fox
event-b,camera-1,deer
event-c,camera-2,fox
```

First model (first.csv):

```csv
event_id,prediction
event-a,fox
event-b,fox
event-c,fox
```

Second model (second.csv):

```csv
event_id,prediction
event-c,deer
event-a,fox
event-b,deer
```

The metadata file is the declared test cohort, not a full training
manifest. Each file must contain precisely one row per event ID. Row
order need not match. Duplicate, unknown or missing event IDs, blank
labels and malformed headers are rejected. Event IDs, stratum and
label strings must be nonempty, whitespace-trimmed, at most 256
characters and contain no control characters. Labels are exact strings
and are not normalized or inferred. A predicted class not represented in
the fixed truth is counted as incorrect, not silently dropped; this
command does not validate a model's full class vocabulary. Each file is
bounded to 64 MiB and 100,000 events, with at most 1,000 declared strata.

```sh
finder-audit paired-event-predictions --metadata metadata.csv --first first.csv --second second.csv --output runs/paired
```

The example reports 2/3 correct for each model, but only one event
correct for both, one correct for the first only and one for the second
only. Equal-stratum accuracy differs: 75% versus 50%, since each
declared stratum has equal weight. This is not automatically class
balance unless your stratum definition encodes class membership.

Outputs: `paired_event_predictions.json`, `report.html`, `run.json`.
The numeric JSON records exact source file hashes and anonymous stratum
ordinals (sorted by the declared stratum string); no event IDs, class
values, stratum names or per-event predictions are included. Aggregate
counts may still reveal small-cell information; review before sharing.
Positive differences mean second minus first, not a relative percent
increase. The report is a descriptive paired comparison, not an
independence check, significance test or evidence of causality/leakage.

```sh
finder-audit render-metadata-report --run runs/paired --output runs/paired-pt --report-locale pt-BR
```

See the [real Mountain Zebra matched-training pilot](../experiments/MOUNTAIN_ZEBRA_PILOT_RESULTS.md)
and its explicit opt-in local prediction export.

## Optional class-balanced diagnosis

Add `--class-support` to the same command. This preserves every
existing event/stratum metric and adds an anonymous class breakdown in
JSON and HTML. Balanced accuracy is the unweighted mean of recall
over the classes present in the fixed test truth, not equal-stratum
accuracy. The majority-class baseline is the largest truth-class
support divided by the total test events; it is a descriptive baseline,
not a classifier trained on test data.

The per-class table reports truth support, total predictions of that
class, paired correctness and recall for both models. Predictions
outside the test truth are counted as errors and reported separately;
they do not create extra classes in the balanced-accuracy denominator.
The overall diagnostics count distinct predicted classes, true classes
never predicted, and the largest prediction share. A single predicted
class on multi-class truth is explicitly flagged, including when that
prediction is outside the truth vocabulary. With one true class, such
a warning cannot establish multi-class collapse. At most 1,000 truth
classes can be reported. This flag is descriptive, not a test of
statistical significance. Legitimate task distributions or supplied
label restrictions also affect these counts.

```sh
finder-audit paired-event-predictions --metadata metadata.csv --first first.csv --second second.csv --class-support --output runs/paired-classes
```

Class ordinals follow sorted exact input labels; no labels or per-event
predictions are published. Anonymity of counts is not guaranteed:
review small-cell aggregates before sharing. Do not interpret an
absent flag as proof of good classification or generalization.
