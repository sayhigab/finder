# Fixed-test chronology

An image model tested at the same camera in the future answers a different
question from testing at previously unseen cameras. `event-chronology`
checks the declared training pool against a **fixed** test set. It never
makes assignments, removes records, trains a model or measures accuracy.

Use the same event interval CSV as [event-temporal](EVENT_TEMPORAL.md).
Declare a unique event ID, camera/group, partition, clock domain and both
interval bounds. Use all three empty clock fields for unknown timing.
Times are canonical integer seconds in explicitly declared local clock
domains, not inferred dates. Validation rows are counted but unused.

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
a,camera-a,train,clock-a,0,20
b,camera-a,train,clock-a,70,90
c,camera-a,test,clock-a,100,105
d,camera-b,test,,,
```

```sh
finder-audit event-chronology --metadata events.csv --gap-seconds 0 --gap-seconds 60 --gap-seconds 3600 --output runs/chronology
```

Repeat `--gap-seconds` for up to 32 distinct nonnegative integer
thresholds (no default, maximum 2^63−1). For each group and declared clock
with any test events, identify the earliest test **start**. Training
starting at or after that boundary and training straddling or touching it
are counted separately and not retained. Among strictly earlier training
events, hypothetical retained events must have
`first_test_start - train_end > gap_seconds`. Equality is excluded. The
test set stays unchanged for every gap. Training without comparable test
and unknown-clock training cannot be treated as eligible by this audit.
Results count retained training, training sacrificed beyond the strict
baseline, test events with any retained same-domain training, and test
domains/groups still supported. This does not guarantee class coverage,
enough training data or independent animals. Even a domain with retained
training can be unsuitable for a model.

Outputs: `event_chronology.json`, offline `report.html` (EN/PT-BR) and
`run.json`. No event IDs, file names, individual timestamps or coordinates
are included. The file is bounded to 64 MiB and 500,000 event rows. A
dataset with no declared train or no declared test is rejected; unknown
clocks are not assigned a fabricated order.

```sh
finder-audit render-metadata-report --run runs/chronology --report-locale pt-BR --output runs/chronology-pt
```

See the [Camdeboo negative preflight and Kgalagadi real metadata check](../experiments/KGALAGADI_CHRONOLOGY_RESULTS.md).
The fixed-test approach is inspired by [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html),
but here the gap is elapsed seconds over intact event intervals, not rows.

## Optional label coverage

Add `--labels labels.csv` to audit declared single-label class support
without changing the fixed event plan. Supply exactly one row per event
(including validation), with exact columns `event_id,label`. Use a blank
label for unavailable or task-excluded labels; this does not imply the
source has no annotation. Missing, duplicate or extra event IDs are
rejected. The input is bounded to 64 MiB / 500,000 rows and labels are
opaque exact strings, not inferred species. No label values are published.

```csv
event_id,label
a,fox
b,deer
c,fox
d,
```

The optional report separates known and unknown test labels, known and
unknown retained training, labels absent globally, and known test events
without matching retained labels globally or in the same declared
group/clock. Global support may exist without same-domain support; unknown
test clocks cannot have same-domain support. All losses are relative to
gap zero, even if zero is not requested. These counts are not accuracy,
class balance or adequate sample size. See the
[real Kgalagadi label study](../experiments/KGALAGADI_LABEL_SUPPORT_RESULTS.md).

Independent replication on [Mountain Zebra](../experiments/MOUNTAIN_ZEBRA_LABEL_RESULTS.md)
shows why global class coverage and same-domain coverage must be distinguished:
all 19 clock domains retained training, but 104 additional labeled test
events lost same-domain label support at a 24-hour buffer.

A [matched model pilot](../experiments/MOUNTAIN_ZEBRA_PILOT_RESULTS.md)
uses an unchanged future test and equal training counts in each
label/domain stratum. Only five training events were substituted;
the frozen ResNet50's pooled accuracy changed by one correct event,
not evidence of a general temporal leakage effect.
