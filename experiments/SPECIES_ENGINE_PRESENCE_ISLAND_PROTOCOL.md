# External presence challenge: Island Conservation camera traps

Protocol 2026-12-25. Evaluate the same frozen binary head (SHA256
`fca3759491b2e29f1f5c829a092b9de200ba88f5fda691f12787afa3f83c3885`).
No species labels are predicted, no recalibration, no retraining. This is
an external-source presence test of mammalian animals and empty frames,
not a regional species-identification benchmark.

Source: [Island Conservation Camera Traps](https://lila.science/datasets/island-conservation-camera-traps/),
provided by Island Conservation; [CDLA Permissive 1.0](https://cdla.dev/permissive-1-0/).
Pinned 1.02 metadata archive SHA256
`da2e3506bd7f15a5385dd36c022105aeb7421195f83dfab87e92eecac6e7ac95`
and JSON SHA256
`f382780d3dbec9ab98b478bd4720c013bed64b05fd9d2f033ef364b065b4463a`.
Metadata-only feasibility: 127,410 images, 142,341 annotations, 123 camera
locations, 49 classes; labels include source-declared nonmammals and unknowns.
No sequence IDs are supplied. Published timestamps are inferred by OCR, not
original sensor metadata, so time-based separation is an imperfect surrogate
for event separation. Camera groups are not independent islands; correlation
between locations and domains is possible.

Restrict single-annotation images with valid dimensions, safe source-relative
paths and parsed timestamp. Mammal categories fixed before accessing photos:
cow, donkey, cat, dog, rat, rabbit, coati, seal, goat, pig. Require a single
valid bounding box for animals and no box for explicit empty. Do not fetch
human, unknown or eye-shine labels. For each location, use one animal and
one empty image with inferred time distance 30 minutes to 2 hours inclusive.
Rank animal ID then eligible empty ID using SHA256 seed
`finder-presence-island-v1`. Keep every eligible location; no post-review
replacement. This temporal restriction is a proxy to reduce illumination
and camera-setting mismatch, not proof of distinct events. Metadata-only
inspection identified 53 locations with a potential temporal pair.

Publish aggregate support and manifest digest before retrieving photos.
Read only selected photos. Review full frame and annotated crop before
predictions; exclude whole pairs for unreliable availability, unclear content,
multiple animals or human/privacy concern. Match the actual 22 WCS training
pairs by reconstructed review and hashes. Duplicate screen: primary exact
byte/pixel, dHash distance <=6, full-frame SIFT/homography across WCS training
versus Island Conservation. Retain same-source within-test pairs only if
unique exact file and pixel hashes across all selected pairs. A secondary
masked geometry diagnostic (fixed top/bottom 12%) may characterize candidate
inflation, but cannot relax the primary screening or add scores.

Report complete pair count, recall and false positives at fixed score cutoffs
0.50, 0.80, 0.90, 0.95, strict paired-ranking accuracy and ties, baseline
always-animal and always-empty, descriptive low-chroma strata. Exact
one-sided 95% false-positive bound under simplifying independent-location
assumption (not a definitive confidence interval across islands).
If fewer than 29 retained locations, results are exploratory. Even 29
locations cannot establish robustness across collections. No automatic
identification release. Do not publish raw photos, camera IDs, timestamps or
sensitive locations. This test does not change the original WCS experiment.
