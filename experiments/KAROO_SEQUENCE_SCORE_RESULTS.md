# Sequence-score CLI: verification on the locked Karoo models

This is a **software interoperability check using the same locked Karoo
cohort**, not another independent benchmark. The [previous event study](KAROO_EVENT_RESULTS.md)
selected 80 unique events, 240 photos and ten declared locations before
downloading images. The original data was reacquired; the exact ordered
byte and decoded-pixel fingerprints and the entire preflight matched.
The prior visual screening was reused only after those checks.
The previous model results JSON was reproduced byte for byte.

The fixed models were rerun with explicit local-only
`--export-frame-scores`. This exports one label per event, exact frame/event
membership, each frame's probability vector from the fitted event
classifier, and its explicit class order. It does **not** create a frame
ground-truth label. This CLI verifies the alternative mean-probability
pooling rule, not the primary mean-feature prediction of the prior study.
Both previously declared test strata were combined into the test
partition, keeping train and frame membership unchanged. Finder
then recovered test events in known and new declared groups automatically.

| Model | Train / test events | Known-group test (10) | New-group test (40) | Combined test (50) |
|---|---:|---:|---:|---:|
| Raw pixels | 30 / 50 | 6/10 (60%) | 20/40 (50%) | 26/50 (52%) |
| ResNet50 | 30 / 50 | 9/10 (90%) | 30/40 (75%) | 39/50 (78%) |

For both models, all three corresponding prior scope metrics agree exactly,
including confusion cells and descriptive intervals. An independent
direct NumPy mean and scikit-learn/reference group average agree for
train, combined test, known-group test and new-group test (eight scope
comparisons). There are five groups shared by declared train and test,
zero validation events, and no label absent from declared train. The
known/new distinction is relative to provided training membership, not
verified physical camera identity or pretraining history. Tests also
reject missing/extra/repeated scores, unknown event membership, invalid
probability arrays and inputs that exceed the declared budget. No partial
accuracy is produced when coverage is incomplete.

Both local reports (English and Brazilian Portuguese) were checked not to
contain any event/frame/group identifiers, labels or individual probabilities.
The aggregate JSON preserves numeric class indices, keyed by the exact
class-order hash. The model scores here do not measure Finder accuracy
or establish biological recognition, independence, causality, or performance
on additional data. The 33 same-location near-duplicate candidates of
the previous study remain unresolved.

## Reproduce

Reproduce the locked cohort and **actually review** it as described in
[KAROO_EVENT_RESULTS.md](KAROO_EVENT_RESULTS.md). With the complete approved
local preflight files, run in a fresh directory:

```sh
python experiments/karoo_event_evaluate.py --directory runs/karoo --export-frame-scores
```

For each model directory, pass its four private files to the CLI:

```sh
finder-audit sequence-scores --metadata runs/karoo/private-score-inputs/raw_pixels/events.csv --frames runs/karoo/private-score-inputs/raw_pixels/frames.csv --scores runs/karoo/private-score-inputs/raw_pixels/scores.csv --class-order runs/karoo/private-score-inputs/raw_pixels/classes.json --output runs/karoo/score-raw_pixels --report-locale pt-BR
finder-audit render-metadata-report --run runs/karoo/score-raw_pixels --output runs/karoo/report-raw_pixels-en --report-locale en
finder-audit sequence-scores --metadata runs/karoo/private-score-inputs/resnet50_frozen/events.csv --frames runs/karoo/private-score-inputs/resnet50_frozen/frames.csv --scores runs/karoo/private-score-inputs/resnet50_frozen/scores.csv --class-order runs/karoo/private-score-inputs/resnet50_frozen/classes.json --output runs/karoo/score-resnet50_frozen --report-locale pt-BR
finder-audit render-metadata-report --run runs/karoo/score-resnet50_frozen --output runs/karoo/report-resnet50_frozen-en --report-locale en
python experiments/karoo_sequence_score_check.py --directory runs/karoo
```

The recorded aggregate reports:
[Raw pixels JSON](KAROO_SEQUENCE_SCORE_RAW_METRICS.json) SHA-256
`82f8768982acb4362630ca793bb014f15302d994d785f795ec9a6ed40cf2a65c`;
[ResNet50 JSON](KAROO_SEQUENCE_SCORE_RESNET_METRICS.json) SHA-256
`91cfcbb3e4f488b275c16afcd1b96a5f40561cd95078b4c6ba0d08824b16f18e`.
The four source-file fingerprints for each model are inside those reports.
The raw image and prediction tables, source identifiers and model
weights remain local, under ignored run directories.

Command documentation: [English](../docs/SEQUENCE_PREDICTIONS.md) |
[Português](../docs/SEQUENCE_PREDICTIONS.pt-BR.md).
