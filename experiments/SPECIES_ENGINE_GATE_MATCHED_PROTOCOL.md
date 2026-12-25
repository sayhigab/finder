# Matched-location negative development experiment

The initial three-way gate completed a training-only fit after an explicitly
empty validation file was unavailable from the publisher's mirrors. Review of
training metadata exposed a serious confound: 34 of 42 training blanks came
from countries absent from the animal training set; zero blank cameras shared
locations with the animal rows. No independent performance has been measured.

Before retrieving further images or running model scores, fix this correction:
retain the 136 reviewed, unique animal training rows from that fit, and
replace the unmatched blanks with a deterministic selection of up to 60
explicitly empty WCS events. Use the original pinned metadata, same
train-location group, strict event consistency, no inferred empties, no
duplicates of any previously selected event/ID/path. From known-only animal
locations select up to 36, from other-only animal locations up to 24, at most
one blank per location, using SHA-256 seed finder-species-gate-matched-v1
and fixed event/frame ordering. No score-guided selection or backfilling
after image review. Shared known/other locations are excluded from blank
selection to keep strata mutually exclusive. Retain blanks only if visibly
empty without a person, reject if unclear. Require >=24 unique reviewed
blanks, >=12 associated with each animal stratum. Screen within-train exact
byte/pixel duplicates and exclude all endpoints. Fit same frozen encoder,
standardization and class-balanced logistic regression. Report geographic
and camera overlap, counts, and serialization parity. No validation/test
scores, no threshold training, always abstain. This is a training-only
correction, not evidence that the gate generalizes.
