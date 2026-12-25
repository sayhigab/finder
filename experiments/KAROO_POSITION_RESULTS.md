# Karoo controlled position diagnostic (raw-pixel comparator)

Protocol: [locked controls](KAROO_POSITION_PROTOCOL.md). Results: [aggregate JSON](KAROO_POSITION_METRICS.json).

The 240 previously screened source JPEGs matched the exact prior byte and decoded-pixel preflight; there were no cross-location perceptual candidates. The original raw-pixel event model was trained only on the fixed 30 original training events; its original mean-frame-probability accuracies reproduced the prior 100% train, 60% known-camera test and 50% unseen-camera test. No model was fitted to shifted or padded inputs. The test uses all 150 frames of the 50 declared test events, 10 known-camera and 40 unseen-camera events, with 900 calls including the repeated-center control. The maximum repeated-center class probability change was exactly zero. Independent NumPy calculations agreed with every reported metric.

| Position | All test accuracy | All test prediction changes vs center | All test mean absolute true-label score change | Unseen camera accuracy | Unseen camera prediction changes vs center |
|---|---:|---:|---:|---:|---:|
| Center (padded reference) | 58% | 0% | 0 pp | 57.5% | 0% |
| Left | 60% | 22% | 17.32 pp | 57.5% | 25% |
| Right | 48% | 14% | 10.25 pp | 50% | 12.5% |
| Up | 62% | 24% | 16.11 pp | 65% | 27.5% |
| Down | 58% | 12% | 14.24 pp | 57.5% | 10% |

The left-shift accuracy was unchanged on unseen cameras even though a quarter of event predictions changed. Across all test events, moving content right by the locked 324 pixels changed accuracy from 58% to 48% despite the same content and canvas size. Shifting left produced a signed mean true-label probability difference of +0.92 percentage points but an absolute mean difference of 17.32 points. The absolute difference reveals changes hidden by cancellation in the signed mean.

These observations are a controlled diagnostic of **this raw-pixel classifier**, not a benchmark of Finder accuracy. The reference is the centered padded canvas, not the original photo. The border can create an artificial domain shift; bilinear resizing and the whole-image position may introduce cues. This neither isolates animal location nor demonstrates causation, independent generalization, statistical significance, or that an alternative position improves the model. The prior Karoo cohort was reused deliberately for a regression challenge, not independent validation; the stronger ResNet50 was **not** tested under this positional protocol.

Reproduction: follow [the acquisition and screening protocol](KAROO_POSITION_PROTOCOL.md), verify the previously published preflight, then run from the checkout:

```sh
python experiments/karoo_position_evaluate.py --directory runs/karoo --output runs/karoo/position-results.json
```

The script requires the installed Finder demo dependencies and all locked, local, previously screened files. It creates a private event manifest and returns aggregate JSON only. It refuses changed cohort hashes, invalid baseline accuracy, changed image bytes or failed reference comparisons. Review small counts and avoid publishing source identifiers or images.

Follow-up: [the frozen ResNet50 position diagnostic](KAROO_RESNET_POSITION_RESULTS.md) now tests the same cohort, with its original resize-and-crop preprocessing explicitly treated as a confound.
