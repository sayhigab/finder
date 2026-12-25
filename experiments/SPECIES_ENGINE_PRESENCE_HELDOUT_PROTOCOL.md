# Locked held-out presence challenge (2026-12-25)

This challenge evaluates only the frozen binary presence head
(SHA-256 `fca3759491b2e29f1f5c829a092b9de200ba88f5fda691f12787afa3f83c3885`),
not the six-species ranker. It is a WCS site-disjoint challenge, not independent
external-source validation. Earlier WCS holdout images were reviewed without model
scores; the old selection and the separate gate selection are excluded by event,
image ID and path. No change to weights or decision thresholds is allowed.

Using the pinned source metadata and original WCS location splits, select a
single animal event (one valid species-labelled box) and a distinct explicit
empty event in each eligible validation/test location. Known taxa and prespecified
other taxa follow the gate protocol. Rank locations, events and frames by
SHA-256 with the fixed seed `finder-species-presence-heldout-v1`. Keep up to 30
locations per split, prioritizing locations never selected in either historical
cohort, then allowing new events from previously sampled holdout locations.
No replacements after retrieval, review or scoring. No train locations are
eligible. Report overlap with historical holdout locations. Record any shortfall.

The selection and weights are pinned before accessing new photos. A reviewer
without model scores evaluates both full frame and annotated animal crop.
Only complete pairs with a visible corresponding animal and clearly empty
frame, no person, are retained. Unavailable, unclear, multiple-animal or
suspected mismatch pairs are excluded before scoring. No hidden count or
classification claim for the excluded images. Screen the actual paired training
cohort reconstructed from the historical review and media hashes against both
held-out splits for exact bytes/pixels, dHash distance <=6 and geometric
candidates (standard full-frame search). Also screen across validation/test;
exclude the whole pair containing any candidate endpoint. If reconstruction
or full comparison fails, stop without predictions rather than relaxing the gate.
Report exclusions, complete pair counts, and low-chroma mismatch (not a verified
day/night annotation).

Evaluate the binary head on the full frames at fixed diagnostic cutoffs
0.50, 0.80, 0.90 and 0.95 (animal probability). Report each split separately,
positive recall, false positive rate, paired ranking accuracy (strict animal
score > empty score), score ties, and exact one-sided 95% binomial upper bounds
for observed false positives, under the simplifying independent-location
assumption. Compare to the always-animal and always-empty baselines. Report
numbers as exploratory if fewer than 29 complete independent locations in a
split. No threshold selection, no repurposing test as calibration, no release
of automatic identification. Potential location/illumination confounds remain.

Publish only aggregate support, hashes, and metrics. No raw images, camera
locations, event IDs or paths. This protocol does not change the public CLI,
which continues always abstaining with the experimental head.
