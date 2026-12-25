# Equal-area camera-border sensitivity on the locked Mountain Zebra pilot

[Predeclared protocol](MOUNTAIN_ZEBRA_FOOTER_PROTOCOL.md) ·
[Aggregate results](MOUNTAIN_ZEBRA_FOOTER_METRICS.json) ·
[Original pilot](MOUNTAIN_ZEBRA_PILOT_RESULTS.md)

We reacquired the original 263 camera-trap images, matched the complete
prior preflight byte for byte and restored only the exact documented
review decisions. The original feature digests, training summaries,
and paired correctness reports reproduced for both representations.
Only then did we evaluate the bottom and top border interventions on
the 178 identical test events; training remained unchanged.

The two interventions each covered exactly 43,745,280 of 874,905,600
source pixel positions (5%). They altered 43,359,737 bottom pixels
and 43,684,252 top pixels (pixels with at least one nonzero RGB channel).
No test image was unchanged. The same model-specific transforms were
applied after each intervention, so the stated 5% refers to source
geometry, not the effective receptive field or a verified text region.

## Results

All cells below use the same 178 test events. The last two columns
count changed predictions relative to the original.

| Representation / training arm | Original correct | Bottom correct | Top correct | Bottom flips | Top flips |
|---|---:|---:|---:|---:|---:|
| RGB 48x48 / far | 108 (60.7%) | 127 (71.3%) | 117 (65.7%) | 59 | 17 |
| RGB 48x48 / near | 111 (62.4%) | 127 (71.3%) | 125 (70.2%) | 52 | 24 |
| ResNet50 / far | 152 (85.4%) | 154 (86.5%) | 152 (85.4%) | 6 | 4 |
| ResNet50 / near | 153 (86.0%) | 152 (85.4%) | 151 (84.8%) | 3 | 4 |

Pooled accuracy can be deceptive. The corresponding equal-stratum
accuracies were:

| Representation / arm | Original | Bottom | Top |
|---|---:|---:|---:|
| RGB / far | 43.49% | 50.00% | 46.77% |
| RGB / near | 45.22% | 50.00% | 49.50% |
| ResNet50 / far | 82.00% | 87.00% | 85.86% |
| ResNet50 / near | 86.16% | 85.62% | 85.28% |

In a descriptive reading of the predeclared stratum counts, both
bottom-masked RGB fits scored 83/83, 0/6, 44/44 and 0/45. The two
perfect strata have the same source-label ordinal and the two zero
strata have the other. Since this is a binary classifier, both fits
predicted the same majority class for every bottom-masked test
event. The apparent pooled improvement is therefore not evidence of
better recognition, or an improved model. This is a useful example
of why aggregate accuracy alone can misrepresent an intervention.

The paired correctness table accounts for both directions of change:

| Representation / arm | Original vs bottom (lost / gained) | Original vs top (lost / gained) | Top vs bottom (lost / gained) |
|---|---:|---:|---:|
| RGB / far | 20 / 39 | 4 / 13 | 17 / 27 |
| RGB / near | 18 / 34 | 5 / 19 | 13 / 15 |
| ResNet50 / far | 2 / 4 | 2 / 2 | 1 / 3 |
| ResNet50 / near | 2 / 1 | 3 / 1 | 3 / 4 |

Here lost means correct only on the first input and gained means
correct only on the second. All counts, pooled and macro accuracies
were checked against NumPy and scikit-learn. The full aggregate
includes anonymous strata, paired correctness and prediction flips
for all three contrasts.

## Interpretation

On this cohort, the frozen ResNet50 features were less prediction-
sensitive to either border than the raw RGB model. The bottom mask
changed far more RGB predictions than the equal-area top mask,
and both raw fits collapsed to a majority-class predictor. This is
not direct evidence of reliance on embedded camera metadata:
both masks introduce an out-of-distribution black region, the top
may overlap animals, and the bottom may cover content other than
the footer. Preprocessing can change how much of a border reaches
the classifier. Original accuracy, changes in the two exposure arms,
and robustness to these masks are different questions.

This is a secondary intervention on the same small selected cohort,
not an independent validation, a causal estimate, a statistical
significance test, or a Finder accuracy measurement. The tiny
six-event stratum can strongly influence equal-stratum means. A
future independent cohort with verified footer coordinates and
additional controls may test whether the observed collapse
generalizes; this experiment does not establish that.

## Reproduction

Follow the [original selection and media preflight](MOUNTAIN_ZEBRA_PILOT_SELECTION.md).
The evaluator uses the same pinned official weights and software
environment as the original evaluation. It refuses a changed
selection, review, media fingerprint, weight checksum, original
feature matrix, fit summary or paired report. An existing result
file is not overwritten.

```sh
python experiments/mountain_zebra_footer_evaluate.py --directory runs/mtz/pilot
```

Compare the new `footer-results.json` to the published aggregate
(SHA-256 `1f8a00167a2a154a8fb9922d496468c1f2938656c721ab667b66cf2f5dbfca74`).
Raw media, source identifiers and individual predictions are not
distributed. The publisher and licensing information are documented
in the original selection protocol.

## Standalone class-balanced verification

The original 263 verified images were reacquired and the complete
border results reproduced byte for byte. We exported all twelve
model/arm/contrast prediction pairs locally and used
`finder-audit paired-event-predictions --class-support` on each.
Every prior paired event report matched exactly; NumPy counts and
scikit-learn class recall independently confirmed the new diagnostics.
See [the class-support aggregate](MOUNTAIN_ZEBRA_CLASS_VERIFICATION.json).

| Model / arm | Original balanced accuracy | Bottom | Top | Distinct predictions after bottom |
|---|---:|---:|---:|---:|
| RGB / far | 54.25% | 50.00% | 56.04% | 1 |
| RGB / near | 54.26% | 50.00% | 56.84% | 1 |
| ResNet50 / far | 84.48% | 85.86% | 85.07% | 2 |
| ResNet50 / near | 85.46% | 83.90% | 85.26% | 2 |

The majority baseline is 127/178 (71.35%). For both RGB bottom
variants the minority recall was exactly zero, and the CLI flagged
a single predicted class on multi-class truth. These numbers differ
from equal-stratum accuracy because classes and strata are distinct:
the four strata are not equally sized even within each class.
This verifies the diagnostic on the already evaluated cohort; it
does not independently validate the model or prove footer reliance.

To reproduce the private CSV exports and standalone installed-CLI
verification, use fresh local output directories:

```sh
python experiments/mountain_zebra_footer_evaluate.py --directory runs/mtz/pilot --export-paired-inputs
python experiments/mountain_zebra_class_verify.py --directory runs/mtz/pilot
```

The verifier requires the exact previous border metrics, compares
all twelve original paired reports, and checks the class aggregates
against sklearn and NumPy. See the [generic CLI guide](../docs/PAIRED_EVENT_PREDICTIONS.md).
Only anonymous counts and provenance appear in the committed
verification JSON (SHA-256
`af381cf13b7ad580b247ce4e399c48377f2b3c23d4a25f6b6ab5e34a0ae42eaa`).
