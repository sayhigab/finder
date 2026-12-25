# Expanded Finder species engine: V2 development result

**A trained model, not a validated identifier.** The detector and two six-class
ranking heads are new weights trained on reviewed WCS camera-trap images over the
same frozen generic MobileNetV3-Small ImageNet encoder. Neither a third-party
species service nor a paid API performs the inference. The dataset is not a
verified Atlantic Forest cohort; historical source taxonomy is unchanged.

## Training support

The original [expansion protocol](SPECIES_ENGINE_EXPANSION_PROTOCOL.md)
locked 166 positive candidates and 25 matched blank candidates before media
access. Both historical selection hashes were reproduced. All 191 were
downloaded and manually reviewed for visibility and plausibility, not expert
species determination: 108 positive, 17 blank, 62 unclear, four suspected
label mismatches. Only nine matched camera groups survived, below our preset
minimum of ten. We did not lower the minimum. The
[supplemental protocol](SPECIES_ENGINE_EXPANSION_MATCH_PROTOCOL.md)
locked 26 additional events before access, from cameras lacking either a
reviewed animal or a reviewed blank. All 26 were retrieved; five positive,
ten blank, 11 unclear. After joining the original 136 reviewed positives,
exact file/pixel grouping (no duplicate removals), and retaining only one
reviewed blank per camera with a retained animal, the final training set was
249 animal images and 19 same-camera blanks, 268 total. The animals span 199
camera-location groups. The 19 matched negatives remain limited and cannot
support a deployment threshold.

The paired ranking heads use identical 213 known-class photos (source class
counts: paca 40, historical armadillo 39, tayra 37, ocelot 40, coati 28,
crab-eating raccoon 29). Remaining positive photos support detection only.

## Changes and engineering smoke checks

The new bounded spatial detector uses a higher-resolution 14×14 grid from
intermediate backbone layers rather than 7×7. It learns a small convolutional
head with objectness and bounded box predictions, and is trained with
horizontal reflection plus matched blank negatives. See the
[fixed fit protocol](SPECIES_ENGINE_EXPANSION_FIT_PROTOCOL.md).

| Development-only measurement | V1 | V2 |
| --- | ---: | ---: |
| Mean intersection-over-union (249 animal images) | 0.640 | 0.723 |
| IoU ≥ 0.5 (249) | 143 | 220 |
| Mean maximum score (19 blank images; uncalibrated) | 0.365 | 0.092 |

These are **training/development measurements**, not held-out accuracy.
V1 fitted 136 of the positive images; V2 fitted all 249. Its improvement on
this mixed development cohort does not establish better generalization.
Both full-frame and oracle-crop ranking fit 213/213 in-sample top-1.
Using the V2 detector's own proposals, top-1 was 208/213 and top-3 213/213.
The predicted crop is not ground truth. High in-sample performance is
expected to overestimate real performance. The model must always abstain;
the blank example still supplied an incorrect closed-set top candidate
despite a low detection score.

The CPU fit completed in approximately 43 seconds, and an independent
repeat in approximately 46 seconds reproduced numerically identical
artifacts. A third run (approximately 46 seconds) recorded distinct exact
digests for the full training cohort and the ranking-only subset; all
numeric weights were unchanged. See the machine-readable
[metrics](SPECIES_ENGINE_EXPANSION_METRICS.json). No validation/test images
were used in fitting or predictions. The previous external Costa Rica failure
is not erased by these results.

## Next independent evaluation

Lock separate camera-group cohorts before opening photos, with verified
source boxes, exact and near-copy screens, and true blanks. The independently
released [Oregon Critters](https://lila.science/datasets/oregon-critters/)
collection has manually annotated boxes and false triggers under CDLA
Permissive; it is a promising test of localization/presence, not a test of
the six Neotropical species. Use different known-taxon photos for species
ranking. Measure performance by camera and species, not just per-image.
No deployment threshold or automatic identification is justified yet.

Source acknowledgements: [WCS Camera Traps](https://lila.science/datasets/wcscameratraps/)
under CDLA Permissive, torchvision MobileNetV3-Small ImageNet weights.
No original source photos, camera identifiers or pretrained weights are
redistributed; the new numeric head files are independently produced.
