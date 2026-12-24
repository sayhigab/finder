# Locked Snapshot Karoo event-level classifier pilot

This independent dataset cohort is distinct from Caltech, SWG, Wellington and
Malawi. It is not a verified ImageNet pretraining holdout. No selected image
bytes have been acquired, viewed or evaluated for this experiment.

## Data and selection

Use the pinned [Snapshot Karoo season 1](https://lila.science/datasets/snapshot-karoo)
metadata archive and hashes in [KAROO_SEQUENCE_RESULTS.md](KAROO_SEQUENCE_RESULTS.md).
The publisher uses CDLA-Permissive, removed human-containing images, and
explicitly says labels are reliable only at sequence level.
We therefore use **whole declared events**, not frame species labels.
Choose source animal categories kudu (4) and gemsbokoryx (5).
Eligibility: exactly three records, unique one-based frame numbers 1–3
and count 3, one location, non-corrupt, positive declared image dimensions,
unique references, exactly one target sequence-level category on every
record, no other label anywhere in the event. Reject inconsistencies.
No human labels are selected. Do not infer frame-level animal presence.

Use every location with at least four such distinct events per label; rank
locations by SHA-256 of UTF-8 `42:location:<key>`. First half (floor) are
training/seen-test locations; remaining locations held out. In each location
and label choose four events by SHA-256 `42:event:<seq_id>`. In training
locations first three events train, fourth seen-test; in held-out locations
all four held-out. Within each event use **all three frames** in declared
ordinal order, compared to the original metadata. Expected 10 locations,
80 events/240 frames (30 train, 10 seen-test, 40 held-out).
If counts differ, stop before images; do not tune the selection.
Record the selection digest and aggregate counts publicly before downloading.
No source IDs, locations, file paths, raw photos or frame predictions are published.

Fetch explicit public image paths (no zip of all images), cap 8 MiB each and
768 MiB total, 40M decoded pixels per frame. Require declared dimensions,
JPEG single-frame normal orientation; fail on unsupported format, missing
file or exact duplicate decoded pixels between different events. Within-event
duplicate pixels are measured, not used as independent samples. Do not replace
failed frames/events. Check bounded cross-event perceptual candidates and
review up to 20 zero-distance cross-location pairs plus 10 other
cross-location pairs ordered by distance then deterministic indices.
Report unresolved candidates; exact hashes are not proof of independence.
Keep review images and source files private; if an unexpected person appears,
do not retain/redistribute their image and terminate this locked pilot.

## Fixed model and event prediction

Use an untrained raw 48x48 RGB feature baseline (bilinear, unit scale)
and frozen [ResNet50](https://docs.pytorch.org/vision/main/models/generated/torchvision.models.resnet50.html)
ImageNet1K V2, pinned weight SHA-256
`11ad3fa62ca79e40addfd354a8ec4b7c75143b3038b8d2a807fbc68deab379ca`.
CPU evaluation, official transforms, pooled 2048-vector; no fine-tuning.
For each model, average the three frame feature vectors to one vector
per event before fitting logistic regression (C=1, max_iter=1000,
random_state=42; StandardScaler only for frozen features).
Fit solely on train events. For the raw baseline use no fitted scaler.
Use the fitted event model on mean event features for the primary prediction.
Also evaluate each frame's probability under that same linear model and
average three probability vectors for a predeclared alternative event
pooling rule (no frame accuracy, no training on frame labels).
Report both event accuracy and equal-camera event accuracy on seen and
held-out, macro-F1 and per-class confusion, event/camera support and
hierarchical descriptive interval for >=5 groups. No numerical performance
minimum: this checks transfer of the audit to a new dataset with event-level
labels, not a leaderboard. Report all results without selecting the better
pooling rule on test. No box or mask-based causal claims: no frame boxes or
verified animal visibility in source.

Frames in an event can contain no visible animal; events in a location
are not independent draws, and camera IDs are declared location keys, not
verified physical hardware. Repeated/dependent captures, illumination,
background and pretraining overlap remain possible. A poorer held-out score
is descriptive, not proof of shortcut learning. A good score does not prove
recognition of the animal rather than context.

## Metadata lock

The deterministic metadata-only selection completed with 30 train events,
10 seen-test events, 40 held-out events, ten locations and 240 frames.
Normalized cohort fingerprint:
`50fae7a77f02f8a0480312cced25461c449cc4fe10479dc91fc41afeaa93c554`.
Private selection JSON SHA-256:
`3d9793786a744f37dfa5f60474a8ddbad34f60a007a3a8e3589feeb650b8e547`.
No selected image bytes were accessed before locking these values.
