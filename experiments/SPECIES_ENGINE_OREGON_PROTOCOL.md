# Fixed external localization challenge: Oregon Critters

The objective is independent, unknown-mammal localization; not identification
accuracy for the six Neotropical target taxa. The training artifacts are frozen
at the expansion results commit 406fd955d060fafc1c150dddfc65fec4a99a5d36.
No training/calibration or threshold selection on this cohort. Both heads must
always abstain. Compare V1 and V2 on identical images and report negative outcomes.

Source: [Oregon Critters](https://lila.science/datasets/oregon-critters/),
metadata release 2026.03.04, CDLA Permissive; zipped metadata SHA-256
0b649fc7ffc90df9c7dc9a8a79dadd3a387e9b7dae9be9ad189beb3ec5dcc5ac.
The provider's split is not location-disjoint. Neither model was trained on this
dataset. Only provider test rows with exactly one explicitly annotated valid
mammal box, no sequence-level annotation, and a nonempty location are eligible;
for descriptive blanks require an explicit single empty annotation with no box.
Twelve mammal categories have quotas of 6 each, then 18 blanks, one image per
location globally. The fixed category order and seeded SHA-256 order are in the
selector; do not backfill after downloads, review, or screening. If a quota
cannot be met report it. Store only aggregate counts and hashes publicly, no
photos, identifiers, paths or location records.

Before inference, verify the selection digest, format/dimensions and bytes;
review visible single annotated animal or explicit empty, exclude uncertain,
multiple animals, people, or mismatched boxes. Use all 268 verified V2 fit images
(which include the V1 136) for cross-screen: exact file/pixel hash, dHash distance
<=6, and existing bounded full-frame geometric verifier with complete search.
Exclude every external endpoint of any cross candidate and of any within-cohort
exact/dHash candidate. Do not silently mask footers or relax this screen.
Only evaluate surviving reviewed rows; report candidate counts and exclusions,
source and final support, and absence of matching positive/blank locations.
If fewer than 24 positives or 8 categories remain, report exploratory small
sample and do not claim a broadly supported result. For each detector report
mean/median IoU, proportion IoU >= .5, true box center inside predicted crop,
per-category support and IoU>=.5, paired wins/ties/losses, CPU inference time.
A fixed whole-frame box baseline reports the same localization metrics.
Blank score distributions are descriptive only (unmatched sites), never a
calibrated presence threshold. With no identification of Oregon species by
the ranker, report any six-class rankings as unknown-only and always abstain.
No public per-image predictions. This cohort becomes development evidence
after results and cannot serve as fresh validation for subsequent tuning.
