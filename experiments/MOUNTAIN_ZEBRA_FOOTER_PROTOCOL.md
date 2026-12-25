# Locked Mountain Zebra border sensitivity protocol

This secondary, descriptive experiment uses the already reviewed, byte-pinned
263-image selection from [the Mountain Zebra pilot](MOUNTAIN_ZEBRA_PILOT_PROTOCOL.md).
It reuses both original 80-event training arms and their identical 178-event
test set. No selection changes or parameter search are permitted. The question
is whether predictions change under a fixed bottom-border intervention compared
with a same-area top-border intervention. The prior visual review noted camera
footers; this is not an independent cohort or a verified text segmentation.

Before accessing media in this experiment, fix the following rules:

* Require exact prior selection, media and review fingerprints. Original full
  RGB feature matrices, original fit counts and original paired report must
  reproduce before extracting perturbed features.
* For each test image of height h, replace exactly max(1, floor(h/20)) rows
  at either bottom or top with RGB (0,0,0). Preserve width, height, all other
  pixels, and training images. Require disjoint borders. Do not tune the width
  by inspecting outcomes. Record aggregate masked area and changed-pixel counts.
* Examine both original representations (48x48 RGB, frozen ResNet50) and both
  original training arms (far and near exposed). Fit StandardScaler and
  logistic regression (C=1, max_iter=2000, random_state=42) on original training
  features only. Apply the exact same fitted model to original, bottom and top
  test inputs, with unchanged preprocessing.
* Report paired event correctness and prediction disagreement for original vs
  bottom, original vs top and top vs bottom, pooled and equal-stratum accuracy.
  Independently recompute these metrics from NumPy/sklearn, and check original
  fit and predictions against the published pilot. Report all arms and models.
* All image bytes and individual event outputs remain local. Publish aggregate
  results, provenance, code and limitations only.

The top border is an area control, not a verified animal-free region; either
intervention may obscure an animal, background or text. A black border changes
the input distribution; neither a larger bottom effect nor lack of such an
effect proves or rules out a shortcut mechanism. Results apply only to this
locked cohort, model and intervention. No inference of independence or causal
attribution is justified. No changes are made to the original pilot.
