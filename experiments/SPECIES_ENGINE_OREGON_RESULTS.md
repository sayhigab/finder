# Independent Oregon localization: improvement, but not ready

The fixed V2 detector improves box overlap on genuinely new camera images,
but it still misses most animals and gives high objectness to empty frames.
It is **not validated for automatic identification or presence detection**.
This challenge contains no target species of the six-class classifier.

## Cohort and leakage screening

[Oregon Critters](https://lila.science/datasets/oregon-critters/) (Appel,
Lesmeister, Kay, Hallerud, Tosa and Levi, metadata 2026.03.04; CDLA Permissive).
[Protocol](SPECIES_ENGINE_OREGON_PROTOCOL.md) and
[locked selection](SPECIES_ENGINE_OREGON_SELECTION.json) were published
before photo access. Frozen V1 and V2 were not trained on Oregon.
The provider's splits share locations; our selection uses one image per
location, not claimed independent capture events. No location-matched blank
comparison was possible.

| Stage | Count |
| --- | ---: |
| Locked, distinct locations; all retrieved | 73 |
| Candidate animals / explicit blanks | 70 / 3 |
| Visible animal / unclear / visible blank (nonexpert review) | 52 / 18 / 3 |
| All verified V2 training photos vs all Oregon photos | 19,564 pairs |
| Exact cross groups (file or decoded RGB) / dHash cross pairs | 0 / 0 |
| Geometric cross candidates / external endpoints excluded | 226 / 12 |
| Within-Oregon exact endpoints / dHash endpoints | 0 / 2 |
| Reviewed and retained positives / blanks | 43 / 2 |

The selected class quotas could not be filled for northern raccoon (4 instead
of 6) or blank (3 instead of 18) after requiring distinct locations. No
replacement was made. The conservative screen retained all 12 positive
categories, but support per category is only 1–6 photos. Candidate geometric
matches are not confirmed duplicates; potential footer/background matches were
not silently excluded from the screen. Review, hashes and all 268 training
media were reconstructed and checked against their frozen digests. An initial
serialization error (NumPy boolean-to-integer count) was fixed without changing
selection, scoring or metrics; the repeated screen was byte-identical.

## Frozen model comparison

IoU is the area of the intersection divided by the union of predicted and
reference boxes. IoU >= 0.5 is a localization hit, not species accuracy.

| Metric | Full frame baseline | V1 | V2 |
| --- | ---: | ---: | ---: |
| Mean IoU | 0.1674 | 0.1849 | 0.2373 |
| Median IoU | 0.1253 | 0.1312 | 0.1444 |
| IoU >= 0.5 | 1/43 (2.3%) | 4/43 (9.3%) | 10/43 (23.3%) |
| True box center inside proposal | 43/43 | 19/43 | 18/43 |
| CPU localization only, 45 retained frames | N/A | 1.289 s | 1.309 s |

V2 has higher paired IoU on 23 images, ties on 3, and lower IoU on 17.
The mean improvement is modest; 33/43 positive images still miss the 0.5
overlap criterion, and center coverage actually drops by one. The whole-frame
baseline has perfect center coverage by definition, but generally poor overlap.
Neither detector supports a practical crop-only pipeline yet. CPU timings
exclude image decode, ranker, duplicate screening and model load.

The two retained blank frames are not a reliable detection study. V1 assigns
scores 0.055 and 0.120 (mean 0.087); V2 assigns 0.650 and 0.981 (mean
0.816). V2's high empty-frame scores are a warning against trusting
training-set separation. On all 45 non-target or blank frames, maximum
six-class crop ranking scores reach 0.996 (V1) and 0.997 (V2). These are
uncalibrated numbers, not probabilities of correct identification.

The independent result is mixed and negative for readiness. Both pipelines
retain mandatory abstention and no acceptance threshold. No automatic
identification was made. Oregon has now become development evidence; do not
reuse it as fresh validation after tuning.

## Reproduction

The selection and evaluation scripts are
[species_oregon_selection.py](species_oregon_selection.py),
[species_oregon_media.py](species_oregon_media.py) and
[species_oregon_eval.py](species_oregon_eval.py). Use the pinned metadata from
the protocol and original WCS training cohorts as described in the
[expansion report](SPECIES_ENGINE_EXPANSION_RESULTS.md). Reconstruct the
private score-free review and verify its SHA-256 before running inference.
The evaluator refuses altered training media or frozen model weights.
The [aggregate metrics JSON](SPECIES_ENGINE_OREGON_METRICS.json) contains
all counts, exact model and cohort pins, and per-category support. Raw images,
camera identifiers, file names, site locations and per-image scores are not
redistributed.

Next priority: obtain a truly separate, licensed species-photo cohort with
explicit taxonomy and source/author groups, compare full frame and crop
rankers, and validate animal detection with diverse independent training data.
The current results do not justify selecting a threshold or enabling automatic
identifications.
