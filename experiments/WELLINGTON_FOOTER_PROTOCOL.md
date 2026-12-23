# Wellington reviewed-footer regression protocol

This is a **post-outcome regression**, not independent validation. The
[Wellington diagnostic](WELLINGTON_GEOMETRY_RESULTS.md) found a shared
camera footer at the bottom of images; the new explicit exclusion option
was developed in response to that finding. Do not tune or choose another
rectangle based on the new outcome.

Use exactly the 48 previously selected Wellington source images, with the
same metadata and ordered source-byte SHA-256 digests from the published
[record](WELLINGTON_GEOMETRY_METRICS.json). Choose the **half-resize JPEG
quality 25** query for each original. This transformation preserves the
footer position, unlike rotated or cropped queries; this narrower
regression deliberately does not address those cases.

Compare full image matching with an explicitly requested bottom-decile
rectangle `(0, 0.9, 1, 1)`, same coordinates on all raw reference and
query rasters. Leave all matching thresholds, candidate budgets and
source selection unchanged. The region is derived from the prior
diagnostic, not an automatically recognized footer. It can remove genuine
scene detail as well. Original image bytes, labels and exact-pixel checks
are retained.

Require both runs to process all 2,304 cross-partition pairs (48 positives,
144 other-source same-location pairs and 2,112 other-source cross-location
pairs). Report all candidate counts, known source recall, other-source
counts stratified by location and featureless coverage. Compare paired
candidate sets: known copy gains and losses and other-source candidates
added/removed. Do not assume other-source pairs are visually distinct;
do not claim population precision. Report any lost copies even if the
review workload improves. No source or transformed images are published.
The next independent evaluation must be chosen separately.
