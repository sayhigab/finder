# Karoo: paired comparison of complete frame probability exports

[Original locked cohort](KAROO_EVENT_RESULTS.md) ·
[Prior sequence-score audit](KAROO_SEQUENCE_SCORE_RESULTS.md) ·
[Aggregate](KAROO_PAIRED_SEQUENCE_METRICS.json) ·
[Independent verification](KAROO_PAIRED_SEQUENCE_VERIFICATION.json)

This verifies a new CLI on the **same** 80 events and 240 original
three-frame JPEGs, not an independent new model benchmark. We
reacquired the original bytes, reproduced the entire ordered pixel/hash
preflight, reused the documented prior visual screening only on the
identical media, and reran the original two models with local-only frame
score export. The original model report and both single-score CLI
reports reproduced byte for byte. The subsequent
[candidate review](KAROO_CANDIDATE_REVIEW_RESULTS.md) examined all 33
same-location candidates; distinct visible content does not rule out
repeated animals or leakage.

The two exports share event membership, frame membership and class
order exactly. The paired CLI averages the three frame probabilities
once per event and compares the same 50 test events, including the
10 known-group and 40 new-group subsets. The source labels are event
labels, not frame truth. No model was selected or changed for this
comparison.

| Fixed test scope | Raw accuracy | Frozen ResNet50 accuracy | Both correct | Raw only correct | ResNet only correct | Both incorrect |
|---|---:|---:|---:|---:|---:|---:|
| All 50 events | 26/50 (52%) | 39/50 (78%) | 24 | 2 | 15 | 9 |
| Known groups (10) | 6/10 (60%) | 9/10 (90%) | 6 | 0 | 3 | 1 |
| New groups (40) | 20/40 (50%) | 30/40 (75%) | 18 | 2 | 12 | 8 |

A pooled improvement of 13 correct events masks two events where only
the raw baseline was correct. In new groups, the stronger representation
has twelve uniquely correct events versus two for the raw baseline.
The two models disagree on 17 test events overall. Equal-group and
pooled accuracy coincide because event counts are balanced by group in
each scope. Independent NumPy and scikit-learn calculations agree on
all three scopes; a missing frame probability in the real second
export is rejected without a partial paired result. Both English and
Portuguese reports were checked for source-ID privacy.

These are scores of the two audited classifier representations, not
Finder accuracy. Known/new groups refer to declared training membership,
five held-out groups provide limited support, and this comparison
does not establish verified independent animals, pretraining separation,
causal shortcut attribution or statistical significance.

## Reproduce

Follow the full locked cohort and review instructions in the
[original experiment](KAROO_EVENT_RESULTS.md), then regenerate both score
exports as in the [single-score CLI check](KAROO_SEQUENCE_SCORE_RESULTS.md).

```sh
finder-audit paired-sequence-scores --metadata runs/karoo/private-score-inputs/raw_pixels/events.csv --frames runs/karoo/private-score-inputs/raw_pixels/frames.csv --first runs/karoo/private-score-inputs/raw_pixels/scores.csv --second runs/karoo/private-score-inputs/resnet50_frozen/scores.csv --class-order runs/karoo/private-score-inputs/raw_pixels/classes.json --output runs/karoo/paired-sequence --report-locale pt-BR
finder-audit render-metadata-report --run runs/karoo/paired-sequence --output runs/karoo/paired-sequence-en
python experiments/karoo_paired_sequence_check.py --directory runs/karoo
```

Only the aggregate and verification are published. Per-event and
per-frame labels, scores, images, paths and identifiers remain local.

## Opt-in class support on the identical cohort

The `--class-support` switch exposes per-class recall, balanced accuracy
and prediction concentration for the complete test set and for each declared
camera-group scope. This is a verification of the diagnostic, not a new
benchmark. We reacquired the same 240 JPEGs, verified the prior byte/pixel
preflight and matching prior screening, and reproduced the model report,
two source score hashes and default paired report byte for byte. Independent
NumPy and scikit-learn calculations checked all three scoped class summaries
and each anonymous class row. The report without the option is unchanged;
the option adds class support only. A missing score in the real second export
was rejected without emitting a partial class report.

| Fixed scope | Truth support per class | Raw balanced accuracy | ResNet50 balanced accuracy | Raw recall (1 / 2) | ResNet50 recall (1 / 2) |
|---|---:|---:|---:|---:|---:|
| All test events | 25 / 25 | 52% | 78% | 44% / 60% | 80% / 76% |
| Known groups | 5 / 5 | 60% | 90% | 40% / 80% | 80% / 100% |
| New groups | 20 / 20 | 50% | 75% | 45% / 55% | 80% / 70% |

Balanced and ordinary accuracy agree here because class support is equal.
Neither model predicts only one class in these scopes, and the stronger
representation improves both classes on the held-out groups. The two
classes and five held-out groups remain limited evidence; the observed
differences are not proof of causal shortcut learning. Ordinals are
scope-local and must not be aligned when truth support differs.

Run the first reproduction commands above with the original thread settings
(no extra BLAS/OpenMP environment overrides). A separate trial setting
`OMP_NUM_THREADS=2`, `OPENBLAS_NUM_THREADS=2`, and `MKL_NUM_THREADS=2`
reproduced all paired hard-prediction metrics but **not** the exact floating
score-file hashes. Removing these extra overrides restored the pinned
fingerprints; byte-level score reproducibility is environment-dependent.

```sh
finder-audit paired-sequence-scores --metadata runs/karoo/private-score-inputs/raw_pixels/events.csv --frames runs/karoo/private-score-inputs/raw_pixels/frames.csv --first runs/karoo/private-score-inputs/raw_pixels/scores.csv --second runs/karoo/private-score-inputs/resnet50_frozen/scores.csv --class-order runs/karoo/private-score-inputs/raw_pixels/classes.json --output runs/karoo/paired-sequence-class --report-locale pt-BR --class-support
finder-audit render-metadata-report --run runs/karoo/paired-sequence-class --output runs/karoo/paired-sequence-class-en
python experiments/karoo_paired_sequence_check.py --directory runs/karoo --class-support-directory runs/karoo/paired-sequence-class
```

[Verification with anonymous class support](KAROO_PAIRED_CLASS_VERIFICATION.json).
The enabled aggregate SHA-256 is
`faa518629bd9485a611c94b43c6a36a501d1b8704243d748df1e90bf833e19e5`.
English and Portuguese reports, raw probabilities and images remain local.

## Opt-in probability quality on the locked Karoo scores

We verified `--calibration` on the exact same 240 JPEGs and 80 declared
three-frame events: the complete preflight, original model result, both
private score hashes and default paired JSON reproduced exactly. This is
a **regression verification on an existing cohort**, not a new independent
benchmark or a claim about the accuracy of Finder itself.

| Test scope | Model | Accuracy | Mean top confidence | Brier (0–2) | Mean log loss | Top-label ECE |
|---|---|---:|---:|---:|---:|---:|
| All (50) | Raw | 52% | 85.09% | 0.75783 | 1.37423 | 33.09% |
| All (50) | Frozen ResNet50 | 78% | 83.21% | 0.34558 | 0.53526 | 11.03% |
| Known (10) | Raw | 60% | 82.91% | 0.64121 | 0.94089 | 23.84% |
| Known (10) | Frozen ResNet50 | 90% | 89.95% | 0.23314 | 0.41392 | 16.62% |
| New (40) | Raw | 50% | 85.63% | 0.78699 | 1.48257 | 35.63% |
| New (40) | Frozen ResNet50 | 75% | 81.53% | 0.37369 | 0.56559 | 11.90% |

In held-out groups the raw baseline's mean confidence exceeds measured
accuracy by 35.63 percentage points, compared with 6.53 points for frozen
ResNet50. The known-group frozen ResNet50's near-zero *overall* signed
gap does **not** mean perfect calibration: the binned ECE is 16.62%.
No exact zero true-label probabilities occurred here. Independent
NumPy calculations and scikit-learn log loss agree with all three
paired test scopes; the single-score and paired diagnostic results also
agree. A real score file missing one frame was rejected before producing
a result. The aggregate JSON and HTML reports in both languages were
checked for source identifiers.

These statistics use equal event weighting, ten fixed confidence bins,
and the entire shared class order. In this small, two-class, five-held-out-group
cohort the bins can contain few observations or dependent events. Lower
loss and ECE are descriptive of this particular cohort; they do not
establish general calibration, causality, or group independence. No
calibrator was fitted or threshold tuned on the test set.

To reproduce after regenerating the exact private exports as described
above, run the original paired command into `runs/karoo/paired-sequence`
and the following commands in a fresh output directory.

```sh
a=runs/karoo/private-score-inputs/raw_pixels
b=runs/karoo/private-score-inputs/resnet50_frozen
finder-audit paired-sequence-scores --metadata "$a/events.csv" --frames "$a/frames.csv" --first "$a/scores.csv" --second "$b/scores.csv" --class-order "$a/classes.json" --calibration --output runs/karoo/paired-calibration --report-locale pt-BR
finder-audit sequence-scores --metadata "$a/events.csv" --frames "$a/frames.csv" --scores "$a/scores.csv" --class-order "$a/classes.json" --calibration --output runs/karoo/raw-calibration --report-locale pt-BR
finder-audit sequence-scores --metadata "$b/events.csv" --frames "$b/frames.csv" --scores "$b/scores.csv" --class-order "$b/classes.json" --calibration --output runs/karoo/resnet-calibration --report-locale pt-BR
for run in paired-calibration raw-calibration resnet-calibration; do
    finder-audit render-metadata-report --run "runs/karoo/$run" --output "runs/karoo/$run-en"
done
python experiments/karoo_calibration_check.py --directory runs/karoo
```

[Aggregate verification and exact input-linked output hash](KAROO_CALIBRATION_VERIFICATION.json).
Only aggregate results and reference code are published; images, identifiers,
per-frame scores and generated local reports are not included.
