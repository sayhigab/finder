# Camera-matched binary presence pilot (training only)

The preregistered three-way matched-location correction cannot meet its
minimum 12 other-stratum blanks: metadata yields only 3 (28 known-only,
3 other-only). Do not fit or report that correction as successful. No new
blank media or scores were inspected. Retain its fixed 31 blank candidates
and independently define a **binary** presence experiment instead:
one visible animal and one visibly empty, different event from the same
location, selected before prediction. For each retained blank, choose the
reviewed animal with the lexicographically smallest preregistered SHA-256
rank ("paired-animal", image_id) using the already fixed matched-v1 seed.
Do not change candidates, replace failed downloads or use classifier scores.
Exclude any pair if media is missing, unclear, contains a person, or either
endpoint matches another exact byte/pixel duplicate; require >=18 unique
complete camera pairs. All images are from the official WCS train split,
so no validation, test score, threshold or performance claim is permitted.
This addresses the empty-vs-animal camera confound, not open-set taxonomy.
Fit a separate binary logistic regression, standardization (train only),
C=1/max_iter=1000/seed42, same frozen encoder, equal number of each class
at each included location. Export two-row numeric logits (zero for class 0,
binary fitted logit for class 1) and verify numerical parity. Expose
experimental animal/empty scores only. No automatic identification.
Unknown out-of-scope rejection still requires distinct taxa and fresh
external validation; this binary pilot cannot substitute for it.
