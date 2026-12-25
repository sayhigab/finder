# External presence challenge on Island Conservation camera traps

The frozen head, trained on 22 actual WCS camera-matched pairs, was evaluated
on a completely separate data source. The selection and protocol were
published before photo retrieval. This is a test of **presence**, not
species identification or calibration.

Source: Island Conservation, [LILA BC](https://lila.science/datasets/island-conservation-camera-traps/),
[CDLA Permissive 1.0](https://cdla.dev/permissive-1-0/). The 1.02 archive
is pinned in the [selection summary](SPECIES_ENGINE_PRESENCE_ISLAND_SELECTION.json).
All 106 selected images from 53 camera locations were obtained; the independent
source supplies camera locations but not event IDs. Time distance of 30 minutes
to two hours was based on publisher-provided OCR-inferred timestamps and is not
guaranteed event identity or matched lighting.

| Stage | Camera pairs |
|---|---:|
| Metadata cohort | 53 |
| Both images visibly acceptable, reviewed before prediction | 37 |
| Retained after conservative duplicate screening | 17 |

No photos were replaced. The review retained 38 animal frames and 50 blank
frames, excluding 18 unclear frames. The full screen compared 4,664 pairs
between the 44 reconstituted training and 106 external images. Zero exact
byte or pixel groups, 9 dHash candidates, 479 geometric candidates and 486
unique candidate pairs. Fifty-five external endpoints were excluded; no
within-external exact duplicate endpoints. Candidate pairs are not proof of
duplication; the exclusion is intentionally conservative, and consequently the
result describes the retained subset, not all 53 locations. Other WCS results
showed the geometric test is sensitive to camera overlays. We have not
overridden the locked exclusion rule.

## Frozen score diagnostics

The animal frame was ranked above its matched blank on **14/17 pairs (82.4%)**.
No ties occurred. The retained 17 animal images comprised 4 cats, 2 dogs,
2 donkeys, 2 goats, 5 pigs and 2 rats, using the provider's category names.
These are not the six species predicted by the Finder species head.
All retained pairs shared the same coarse low-chroma category; this is not
proof of identical illumination.

| Fixed animal score cutoff | Animal frames detected | Blank frames falsely detected | One-sided exact 95% upper bound for blank false-positive rate* |
|---:|---:|---:|---:|
| 0.50 | 13/17 (76.5%) | 4/17 (23.5%) | 46.1% |
| 0.80 | 12/17 (70.6%) | 1/17 (5.9%) | 25.0% |
| 0.90 | 12/17 (70.6%) | 0/17 (0%) | 16.2% |
| 0.95 | 10/17 (58.8%) | 0/17 (0%) | 16.2% |

*Binomial calculation assumes independent camera-location pairs, which is
only a simplifying assumption and may be optimistic given island/project
clustering. Always-animal baseline recall/blank false-positive rate is
100%/100%; always-empty is 0%/0%. No score cutoff was selected, and
zero observed false positives **does not** establish safety. At 0.90, five
animal frames were missed. The head is not calibrated and the sample is
too small for a release decision.

Full-frame CPU feature extraction and scoring plus illumination diagnostics
took 12.97 seconds for 34 images on the cloud test computer, excluding model
load, download, review and duplicate screening. Not a benchmark of Gabriel's
computers. The CLI still abstains unconditionally when this experimental
head is attached.

See [protocol](SPECIES_ENGINE_PRESENCE_ISLAND_PROTOCOL.md),
[selection](SPECIES_ENGINE_PRESENCE_ISLAND_SELECTION.json) and
[aggregate metrics](SPECIES_ENGINE_PRESENCE_ISLAND_METRICS.json).
No source photo, camera identifier, raw timestamp or private media manifest
has been published. This external cohort is now development evidence: do
not call it an untouched test for subsequent model variants.

A complete repeat on the same reviewed media produced an identical private
screen hash and identical aggregate metrics (excluding runtime: 13.52 seconds).
The next development priority is an animal localization/crop-based species
classifier, not adjusting these exploratory score cutoffs. Use a separate
pre-registered held-out source for new model validation.
