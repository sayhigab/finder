# Independent SWG camera-trap evaluation (pre-outcome protocol)

**Status:** metadata-only cohort design. No selected photograph has been downloaded
or inspected and no predictions have been produced for this study. This study is
independent of the Caltech cohorts, not a verified pretraining holdout.

## Dataset and cohort

Use [SWG Camera Traps 2018–2020](https://lila.science/datasets/swg-camera-traps),
specifically the published species bounding-box archive
`swg_camera_traps.bounding_boxes.with_species.zip` (SHA-256
`2aa241381f6949e39e9a86108ad1772555a69402c684ceb703ec659b259db1f4`).
The source page documents COCO Camera Traps format and CDLA-Permissive licensing.
The archive contains metadata for 120,321 images; only an explicitly selected
subset will be fetched. Credit:

> SWG (2021): Northern and Central Annamites Camera Traps 2.0. IUCN SSC Asian Wild Cattle Specialist Group’s Saola Working Group. Dataset.

Choose the supplied labels `eurasian_wild_pig` (12) and `ferret_badger` (5).
The latter is a dataset category, not an independently verified species-level
identification. This pair has suitable camera/sequence support in the metadata.
Do not assume taxonomy beyond the supplied labels.

Eligibility requires a non-corrupt image, explicit location and sequence,
exactly one image-level bounding box of a target label, at least 30 x 30
pixels, finite pixel XYWH within the image (floating-point tolerance 1e-6).
A sequence must have one location and exactly one non-neutral annotation
category across its frames represented in this bounding-box archive; empty, ignore and
blurred (IDs 0, 1, 2) are neutral. Frames absent from this archive are not
verified; sequence purity is limited to available annotations.
Sequences containing human, vehicle, or any other non-target category are
excluded. Select one eligible frame globally per sequence, including across
train and test. No human-labeled images or non-target-labeled images are selected for download.
Location IDs are treated as camera groups, not an independently verified
physical-camera identity or independent geographic site. Do not infer
geographic separation from the grouping.

The metadata-only support check yields 18 locations with at least eight
eligible distinct sequences per class. Use all 18; choose the first nine
locations by SHA-256 ranking with the fixed seed 42 for training/seen testing,
and the remaining nine for held-out testing. For each group and label, rank
sequences and eligible frames by the same domain-separated seeded digest:
six training and two seen-test sequences per class in the training groups;
eight held-out sequences per class in the held-out groups. Expected support:
108 train, 36 seen-test, 144 held-out, 288 total. This increases the number of
held-out groups from five to nine; it does not increase total image count.
Record the cohort digest and aggregate counts before any image downloads.
Do not publish individual image IDs, sequence IDs, site IDs, file paths,
coordinates or photographs. Local selection files stay under ignored runs/.

## Preflight and fixed analysis

Verify the pinned metadata digest and cohort digest. For all selected photos,
verify actual decoded dimensions against metadata, box validity and exact
decoded-pixel duplication across splits before predictions. Record failures
and attrition. No replacement by a different image or camera after selection;
if a selected file is unavailable, dimensions differ, any selected images share exact
pixels, or planned support is incomplete, stop and document the reason rather
than silently change this locked cohort. Review perceptual candidates before
any predictions using the same distance-six dHash diagnostic as the Caltech
study: up to 20 cross-camera zero-distance pairs, then up to 10 further
same-camera and 10 further cross-camera pairs in sorted distance/row order.
Record counts and decisions, not paths; unresolved candidates remain unknown.
This is not a proof of near-duplicate absence.

Fixed models (no model choice or adjustment based on test outcomes):
- Raw 48 x 48 bilinear RGB normalized [0,1], logistic regression C=1,
  max_iter=1000, seed 42.
- Frozen ImageNet-1K MobileNetV3 Small, explicit TorchVision
  MobileNet_V3_Small_Weights.IMAGENET1K_V1, official transforms, global pooled
  feature vector, StandardScaler and logistic regression C=1, max_iter=1000,
  seed 42 fitted only on training data.
- Stronger fixed comparison: frozen ImageNet-1K ResNet50,
  ResNet50_Weights.IMAGENET1K_V2, official transforms, pooled 2048 features,
  identical scaler/logistic regression and training data. CPU eval/inference.
  Record weight source and SHA-256 plus exact versions before fitting.
  External pretraining overlap is unknown. If a model cannot run, report it
  absent instead of replacing it or changing hyperparameters after outcomes.

Primary outcome is equal-camera accuracy of ResNet50 on the nine held-out
groups; 65% is the predefined minimum competency target, not a guarantee.
Report all three models, seen and held-out sample accuracy, macro-F1, equal-camera
accuracy, camera-cluster descriptive intervals and class/group support.
Use Finder paired foreground/background masks, same-area nonoverlapping
background control, and fixed ground-truth class score drops where supported.
Report the same-area comparison only on matched supported samples.
No claims of significance, causation, or universal shortcut detection; nine
groups remain a small, selected sample of locations where both labels occur.
A missed target is a result, not permission to tune on these cameras.

Reference weights: [MobileNetV3 Small](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.mobilenet_v3_small.html)
and [ResNet50](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.resnet50.html).

## Reproduce the metadata selection (no images downloaded)

From the repository root, place the exact published archive under
`runs/swg/metadata.zip`, then run:

```sh
python experiments/swg_selection.py --metadata runs/swg/metadata.zip --output runs/swg/selection.json
```

The program creates a new local selection file and prints only aggregate
support and digests. Reproduction requires the same archive, not an arbitrary
updated version. Do not upload the selection file or other raw source metadata.
A future materialization/evaluation step must honor this protocol and the
published cohort digest before using any photographs.

Metadata-only lock: **288 rows / 18 location groups**, train 108, seen-test 36,
held-out 144 (nine held-out groups). Selection SHA-256:

`d1e44c0921495ae4e1f36d92cd8d537d254f9df6941d7d67be27b129f90b6500`

The digest is defined by sorted-key compact JSON of the ordered selection rows
(ASCII escaping, no non-finite values), encoded as UTF-8. No images or model outputs were accessed; no source location identifiers
are published in this lock.
