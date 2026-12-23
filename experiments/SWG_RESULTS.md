# Independent SWG results: fixed camera-group comparison

**Status:** completed as declared in [the pre-outcome protocol](SWG_PROTOCOL.md).
The [preflight](SWG_PREFLIGHT_RESULTS.md) verified 288 selected photos:
108 training, 36 test photos at known location groups and 144 at nine other
groups. Both supplied classes are balanced within each group. Three fixed
models ran on CPU without tuning or choosing checkpoints on test outcomes.
See [aggregate machine-readable metrics](SWG_METRICS.json). This is a
different dataset from Caltech, not verified independent of model pretraining.

## Original-image classification

| Downstream classifier | Seen (36) | Held out (144) | Held-out macro-F1 | Held-out equal-camera descriptive 95% bootstrap interval |
|---|---:|---:|---:|---:|
| Raw pixels | 32/36 (88.9%) | 110/144 (76.4%) | 0.760 | 61.1–88.9% |
| Frozen MobileNetV3 Small | 31/36 (86.1%) | 122/144 (84.7%) | 0.846 | 80.6–88.9% |
| Frozen ResNet50 | 31/36 (86.1%) | 119/144 (82.6%) | 0.824 | 77.8–86.1% |

Equal-camera accuracy equals sample accuracy here because each group has
equal support. The predeclared **65% ResNet50 held-out competence target was
met**. MobileNetV3 was numerically higher, by 2.1 percentage points; no
statistical superiority is established. The surprisingly strong raw-pixel
baseline and its 12.5-point known-to-held-out gap are important, not a
reason to change the models or omit the baseline.

## Paired interventions at held-out locations

Original and foreground/background masks are available for all 144 held-out
photos. A nonoverlapping same-area background control exists for 143;
the comparison below uses only those 143 matched original, foreground
and control observations. One unavailable control is not counted as zero.

| Classifier | Matched original | Foreground masked | Same-area background control | Foreground drop | Control drop |
|---|---:|---:|---:|---:|---:|
| Raw pixels | 76.2% | 74.8% | 74.8% | 1.4 pp | 1.4 pp |
| MobileNetV3 | 84.6% | 81.8% | 79.0% | 2.8 pp | 5.6 pp |
| ResNet50 | 82.5% | 69.9% | 79.7% | 12.6 pp | 2.8 pp |

On the same 143 observations, mean ground-truth-class probability decreases
for foreground/control are respectively −0.0025/0.0067 (raw pixels),
0.0221/0.0208 (MobileNetV3), and 0.1167/0.0393 (ResNet50).
Negative drop means a score increase, not failure of the calculation.
Background-masked full-image accuracy (all 144) was 45.1%, 63.2% and
65.3%, respectively; this mask covers a different area, so its comparison
is descriptive only.

ResNet50 has a larger foreground than same-area background accuracy drop
(9.8 points of difference), while MobileNetV3 has the reverse direction
and the raw baseline has equal drops. The measured behavior is
model-dependent. Relatively high retained accuracy after object masking may
reflect background or other image signals, incomplete boxes, illumination,
preprocessing or intervention artifacts. It is not a causal shortcut
finding. No one variant is selected after the results and there is no
claim of statistical significance.

## Limits and reproducibility

Nine held-out location groups with both labels are a small selected sample,
not random points across the dataset. Location IDs neither establish
physical camera identity nor geographic independence. Archive metadata
has incomplete sequence coverage; exact decoded-pixel duplicates were zero,
but 38 cross-split near-duplicate candidates remain partly reviewed:
7 provisionally distinct, 3 uncertain, 28 unreviewed. The review used private
contact sheets and an AI assistant, not human gold-standard labels. Do not
use these held-out groups for further tuning. These binary benchmark
results cannot be extrapolated to other animals or deployment conditions.

Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0,
PyTorch 2.7.1+cpu, TorchVision 0.22.1+cpu. Fixed seed 42, four CPU threads
for Torch and numerical kernels. Official weight artifacts were verified
by full SHA-256 before any model fitting. The model provenance and checksums
are in the aggregate JSON. No external service received the images.

Reproduction (after the [materialization and review steps](SWG_PREFLIGHT.md)):
use an environment with Finder installed, scikit-learn and compatible CPU
PyTorch/TorchVision (versions above reproduce this run). The evaluator requires
a verified full preflight plus a completed, documented bounded review for
the exact manifest. Do not mark a review complete without inspecting the
prescribed pairs and recording uncertainty; no inference is run on a confirmed
duplicate candidate.

```sh
python experiments/evaluate_swg.py --dataset runs/swg/dataset --review runs/swg/review/review.json --cache runs/swg/weights --output runs/swg/benchmark
```

The report, per-image model outputs, and local aggregate output stay under
ignored runs/. Published metrics contain role and class summaries and
anonymous group aliases, not raw location or event IDs, paths or images.
The matching review and manifest digests identify this specific run; another
reviewer may make different judgments even for the same selected sources.

Dataset credit: SWG (2021): Northern and Central Annamites Camera Traps 2.0.
IUCN SSC Asian Wild Cattle Specialist Group’s Saola Working Group. Dataset.
[Dataset and licensing](https://lila.science/datasets/swg-camera-traps).
