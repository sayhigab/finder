# Mountain Zebra: matched temporal exposure, fixed future test

[Protocol fixed before media](MOUNTAIN_ZEBRA_PILOT_PROTOCOL.md) ·
[Selection and actual media review](MOUNTAIN_ZEBRA_PILOT_SELECTION.md) ·
[Aggregate metrics](MOUNTAIN_ZEBRA_PILOT_METRICS.json)

The comparison uses the same 178 future test events in two selected
locations and two source labels. Both arms have 80 training events
(20 per label/location stratum). 75 are shared, and the near-exposed
arm replaces five earlier events beyond 24 hours by five events within
24 hours of the earliest full test-window start. All 263 source JPEGs
were reacquired and the complete media preflight reproduced exactly;
the previous manual review applies only because the ordered byte/pixel
and pair fingerprints match. No source images or individual decisions
are published.

The fixed representations are raw RGB resized to 48×48 and frozen
ResNet50 ImageNet V2 pooled features (official weights SHA-256
`11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca`).
Each arm fits its own StandardScaler and logistic regression (C=1,
max_iter=2000, random_state=42) on training alone. All four fits
converged and correctly classified their 80 training events.
No hyperparameter or representation was selected using test accuracy.
There is one image per intact event in this cohort; no separate
frame-level labels were inferred.

| Representation | Far test accuracy | Near-exposed test accuracy | Near minus far | Equal-stratum accuracy, far → near |
|---|---:|---:|---:|---:|
| Raw RGB 48×48 | 108/178 (60.67%) | 111/178 (62.36%) | +1.69 pp | 43.49% → 45.22% |
| Frozen ResNet50 | 152/178 (85.39%) | 153/178 (85.96%) | +0.56 pp | 82.00% → 86.16% |

Paired correctness on the identical test events:

| Representation | Both correct | Far only correct | Near only correct | Both incorrect |
|---|---:|---:|---:|---:|
| Raw RGB | 103 | 5 | 8 | 62 |
| Frozen ResNet50 | 151 | 1 | 2 | 24 |

The equal-stratum metric treats the four strata (83, 6, 44, 45 test
events) equally. In the ResNet50 case, the +4.17 percentage-point
macro change is driven by just one extra correct event in the six-event
stratum, illustrating why macro and pooled results need denominators.
Three ResNet50 test predictions changed correctness, with a net gain
of one, not a large effect. The raw representation has a net gain of
three but remains substantially worse on this selected test set.

**Interpretation:** the five substitutions produced small pooled
differences. Neither this pilot nor the dHash review proves temporal
leakage, independence, or a generalizable advantage for either buffer.
This is not an accuracy measurement of Finder itself. The model may
use camera backgrounds or the embedded camera footer, individual animals
may recur, pretraining overlap is unknown, and location/label strata
are selected for feasibility. The camera clock is recorded naive time,
not verified synchronized time. The data are too limited to conclude
that a 24-hour exclusion gap is universally appropriate. No significance
test or uncertainty interval is claimed.

## Reproduce

Follow [selection and media preflight](MOUNTAIN_ZEBRA_PILOT_SELECTION.md).
Use a local installation with scikit-learn and compatible CPU PyTorch /
torchvision. The evaluator checks the pinned complete preflight and
review digest; reuses the previous explicitly documented decisions
only on an identical candidate and media snapshot; otherwise stops.
The weights loader checks the exact official checkpoint hash.

```sh
python experiments/mountain_zebra_pilot_evaluate.py --directory runs/mtz/pilot
```

Compare `model-results.json` to the published metrics. Feature digests
are recorded for reproducibility; numerical details may depend on the
software/runtime. Paired counts are independently recomputed with
NumPy and scikit-learn. The public JSON contains only aggregate
correctness, anonymous stratum ordinals, model provenance and digests.

## Independent audit of the exported event predictions

The evaluator can export paired input CSVs locally with
`--export-paired-inputs`. It will not publish the files: they contain
the fixed event identifiers, declared strata, source-label ordinals and
per-event model predictions. Use the generic CLI to independently join
the two predictions with the fixed truth; do not merge only the
intersection of successful predictions.

```sh
python experiments/mountain_zebra_pilot_evaluate.py --directory runs/mtz/pilot --export-paired-inputs
finder-audit paired-event-predictions --metadata runs/mtz/pilot/private-paired-inputs/resnet50_frozen/metadata.csv --first runs/mtz/pilot/private-paired-inputs/resnet50_frozen/first.csv --second runs/mtz/pilot/private-paired-inputs/resnet50_frozen/second.csv --output runs/mtz/paired-resnet --report-locale pt-BR
```

Use the same command with `raw_rgb_48` and another output directory
for the raw representation. See the [generic paired comparison guide](../docs/PAIRED_EVENT_PREDICTIONS.md).

[Standalone CLI verification](MOUNTAIN_ZEBRA_PAIRED_CLI_VERIFICATION.json):
reacquired the identical 263 JPEGs, reproduced the original model metrics
byte for byte, exported the two sets of 178 predictions locally and ran
the standalone CLI for both representations. Every paired and
equal-stratum metric matched the original results. English and Brazilian
Portuguese HTML were rendered from verified metadata. Removing a single
prediction from the real export caused the audit to reject the input;
it did not silently evaluate 177 events. Only source/aggregate digests
and counts are committed here.

## Secondary matched-border experiment

[Results and protocol](MOUNTAIN_ZEBRA_FOOTER_RESULTS.md) compare
test-only bottom and top 5% masks with unchanged training and the
same 178 test events. Both raw RGB fits collapsed to the majority
class under the bottom mask despite higher pooled accuracy; the
frozen ResNet50 was less sensitive to either border. This is a
descriptive intervention, not proof of camera-footer reliance.
