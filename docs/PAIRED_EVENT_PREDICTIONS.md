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
