# Locked evaluation protocol — new Caltech camera groups

**Status:** planned before downloading or evaluating the new selected images.
This is an independent *downstream classifier* holdout relative to the earlier exploratory
pilot, not an independent dataset or an established clean pretraining holdout.

## Question and sample

Can the audit reveal sensitivity to camera/site shifts for a more competent
classifier, without conflating this with causality?

Use [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps)
(Beery, Van Horn and Perona, ECCV 2018; CDLA-Permissive-1.0).
Exclude **all six** cameras used in the prior pilot. Use published full-dataset
train/validation group assignments, not the CCT20 benchmark. Metadata-only
eligibility: exactly one bounding-box annotation in an image, opossum or raccoon,
valid box at least 30×30 pixels, identified capture sequence, and ≥20
distinct eligible sequences per species per camera. The eligible untouched
groups are five train cameras and five validation cameras. We determined this
by annotation counts only, before viewing images from these groups.

Selection is deterministic (seed 42), by sorted camera, species and image ID;
shuffle eligible independent sequences after deduplication, pick one image per
sequence; do not select the easiest images. Use 15 training and 5 seen-test
sequences per species per training camera; 20 held-out sequences per species per
validation camera: planned 150 train, 50 seen-test, 200 held-out test. If a
sequence occurs across classes/groups, take at most one globally. Report
ineligible groups and any failures, rather than changing the criteria after
viewing outcomes. Use no frame from the old pilot. Preserve original credit,
record selected frame IDs and data-file hashes privately, and do not redistribute
photos. Export aggregate results and anonymized camera aliases.

Exact decoded-pixel checks occur before fitting. If a test image duplicates
a training or earlier test image exactly, remove that duplicate test row
deterministically and report the attrition before fitting; if that makes any
group too sparse for its intended support, mark the evaluation incomplete.
Never remove perceptually similar images solely on an automated hash threshold:
record candidates separately. Inspect them without seeing predictions.

## Fixed models

- Raw-pixel baseline: 48×48 bilinear RGB pixels normalized to [0,1], logistic
  regression (scikit-learn default C=1, seed 42, max_iter=1000).
- Frozen feature baseline: TorchVision MobileNetV3 Small, explicit
  `MobileNet_V3_Small_Weights.IMAGENET1K_V1`, CPU in eval/inference mode.
  Official transforms; global average-pool features, flatten; train only a
  StandardScaler and logistic regression (C=1, seed 42, max_iter=1000) on the
  selected training set. No test-based tuning, feature selection, checkpoint
  selection, or label threshold changes. Record exact installed versions
  and weight checksum. This external model was pretrained on ImageNet-1K;
  potential overlap with public evaluation images is unknown. Only downstream
  split provenance is verified. Do not claim unseen pretraining data.

Both models predict on unchanged full images and on Finder's paired masks and
same-area background control. If one model is unavailable, report it as absent;
do not quietly replace it after observing test scores.

## Primary evaluation and acceptance

Primary outcome: equal-camera accuracy on the five held-out camera groups;
report simple accuracy, macro-F1, paired mask accuracy drops and label changes,
per-camera/class support, and camera-cluster descriptive intervals. Secondary
outcomes: equal-camera seen-test accuracy, seen-minus-held-out gap, and paired
mask sensitivity by camera. Report all results, including negative effects.
Minimum competency target for the frozen baseline is 65% held-out accuracy;
failure is a measured result, not grounds for changing the protocol. Do not
claim a robust shortcut finding from a weak model. For the foreground-mask
effect, compare the same-area background control on identical supported
samples; background-mask effects are descriptive because the mask covers a
different area. Causal conclusions are out of scope.

Five sampled camera groups are a small number for inference; bootstrap intervals
are descriptive only. No p-value or statistical significance claim. A larger
study must use more independent cameras and a separately locked evaluation.
If results motivate changes, use a new held-out dataset or clearly mark
subsequent comparisons exploratory.

Sources: [dataset](https://lila.science/datasets/caltech-camera-traps),
[MobileNetV3 Small](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.mobilenet_v3_small.html).

### Pre-outcome review clarification (2026-12-23 UTC)

The previous pilot showed that even distance-zero dHash can correspond to
different events at fixed cameras. Before accessing any evaluation predictions,
define the perceptual review workload for the new cohort: scan all selected
images at Hamming distance ≤6 with budgets sufficient for 400 images; inspect
all distance-zero candidates that cross camera groups (if there are more than
20, use the first 20 ordered by manifest row), plus up to ten other same-camera
and ten other cross-camera candidates ordered by distance and row IDs. Record
the actual review count and what was observed. The remaining candidates are
unreviewed; absence of near-duplicate leakage cannot be asserted. This is a
bounded diagnostic, not duplicate-label ground truth or a data exclusion rule.
The study remains locked for the downstream comparison, and no mask or model
result may influence sample selection. Explicitly disclose limited manual
review in the results.
