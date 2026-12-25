# Frozen species head: external Orinoquía challenge

This is a preregistered **external ranking evaluation**, not calibration or a
release gate. Freeze the first training-only head (SHA-256
`7cc91c0a4c3567fdcedc33c53be053a5586255df2f4c4b5dc50c62bb3bc87442`)
and the pinned backbone. No retraining, threshold selection, predictions
during selection/review, or adjustment in response to scores. The public head
must continue to abstain. WCS training data and
Orinoquía Colombia are distinct publisher collections; disjoint physical
locations, original byte identity, and absence of upstream ImageNet
pretraining overlap cannot be asserted merely from dataset names.

Use the [Orinoquía collection](https://lila.science/datasets/orinoquia-camera-traps/)
(CDLA Permissive 1.0), pinned metadata ZIP and inner JSON from the previous
[metadata study](ORINOQUIA_PROTOCOL.md), and the LILA
[taxonomy mapping](https://lila.science/taxonomy-mapping-for-camera-trap-data-sets/)
CSV (SHA-256 `3561ce6c3f23a7349dff63518072092e8ee2c478f262237bcd0a1db6d6aa2005`).
Verify exact species-level mapping for four overlapping classes:
spotted_paca, south_american_coati, tayra, ocelot. Retain the complete six
output classes; the other two have no confirmed corresponding source label.
Out-of-head categories: black_agouti, giant_anteater, lowland_tapir. Empty
is separate. Do not include humans, ambiguous taxa, multi-label or mixed-label
sequences, inconsistent event metadata or missing/unsafe paths.

Choose one frame per event (minimum SHA-256 of canonical JSON
["finder-orinoquia-external-v1","frame",image ID]), order events by the same
hash with "event", and take 20 per known species, 15 per unknown species and
30 empty, maximum three events per source location per category. Require
every quota before accessing image bytes. All 155 selected events are a
single external challenge, not a calibration split. Freeze selection digest
before fetching. Record failures and visual exclusions; no replacement.
Review full image contact sheets, rejecting obscured/unclear/multiple animals,
possible label mismatch, visible people or nonempty empty frames. This is
non-expert visibility screening, not taxonomic certification.

Before evaluating, reconstruct all 240 original WCS training candidates
from pinned metadata and redownload them; use the entire superset because
the original private reviewed subset and file hashes are not persisted.
Compare exact raw and decoded pixel hashes and all cross-source dHash
(distance <=6) and SIFT/homography candidates, no truncation. Exclude
every external endpoint of any such candidate, regardless of score; do
not reinterpret an absent candidate as proof of independence. Record
possible duplicates and same-background dependence, and exclude external
exact duplicate endpoints. No raw images, filenames, per-image decisions,
source labels at individual-row level or camera keys published.

Minimum reviewed retained support: four events and two locations per
known species, at least ten unsupported animals and ten empty images.
If inadequate, report descriptive results only for the gate and do not
publish model scores. Otherwise compute six-way top-1/top-3 overall and
per class, confusion counts, class-uniform top-1 (1/6) and top-3 (1/2)
random baselines, maximum scores for known/unknown/empty and false acceptance
*diagnostics* at fixed 0.5, 0.8, 0.9, 0.95 cuts (not a chosen threshold).
Report support, balanced known accuracy, location-macro accuracy, elapsed
CPU inference cost. No score is a calibrated probability, no claim of
Mata Atlântica or broad field identification reliability, no acceptance
threshold chosen and no edits to published head.

Source citation: Vélez J et al. (2023), *An evaluation of platforms for
processing camera-trap data using artificial intelligence*, Methods in
Ecology and Evolution 14:459–477, DOI 10.1111/2041-210X.14044.
