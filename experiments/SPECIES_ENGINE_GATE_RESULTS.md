# Finder species engine: presence and scope development

## What was actually trained

| Artifact | Data | Claim boundary |
|---|---:|---|
| Original six-label ranker | 156 training images | Historical WCS source labels; no automatic acceptance |
| Three-way scope gate | 178 training images: 100 known, 36 other, 42 empty | Unmatched, geographically confounded development artifact |
| Binary presence head | 44 images: 22 animal/empty pairs from 22 matching camera locations | Camera-matched training-only artifact |

All three use a generic frozen ImageNet MobileNetV3-Small encoder with
independently trained Finder numeric logistic-regression weights. The
three-way gate and binary presence head are distinct; neither is a species
classifier nor validates the original species ranker. The experimental CLI
always abstains when either gate is supplied. No new validation/test
predictions were produced.

## Why the first three-way gate is not ready

The fixed cohort had 486 selected images with one event per selected row
(236 train, 116 validation, 134 test). In the training-only fallback,
236 training images were reviewed: 136 visibly consistent animals, 42
apparently empty, 54 unclear and 4 possibly mismatched. No exact training
duplicate endpoints were removed. One preregistered validation blank was
not obtainable through GCP and Azure (HTTP 404) or AWS (HTTP 503 at check);
no replacement was selected and the full screen is incomplete. There was
no fit or score on validation or test imagery.

A metadata diagnostic exposed potential shortcut learning in the
three-way training cohort:

| Group | Countries and training counts |
|---|---|
| Known | Bolivia 72, Ecuador 23, Guatemala 3, Paraguay 2 |
| Other | Bolivia 6, Ecuador 7, Guatemala 8, Paraguay 15 |
| Empty | Bolivia 8, Kenya 19, Indonesia 14, Laos 1 |

Zero retained empty-camera locations were shared with the animal classes.
The gate could learn biome, country or camera instead of animal presence.
The older source label `Dasypus novemcinctus` includes 13 Bolivian,
4 Ecuadorian and 1 Guatemalan reviewed training rows for this gate. The
historical label is not an assertion of modern species identity following
the taxonomic revision ([Barthe et al.](https://doi.org/10.1093/sysbio/syae027);
[Mammal Diversity Database](https://www.mammaldiversity.org/taxon/1000424/)).
The Guatemalan row particularly needs re-examination; do not silently
remap based solely on country.

## Camera-matched correction

The preregistered [matched three-way experiment](SPECIES_ENGINE_GATE_MATCHED_PROTOCOL.md)
could identify only 28 known-only and 3 other-only matched blank locations,
below the fixed other-stratum minimum of 12. It was blocked before retrieving
these photos. The separately preregistered [binary presence pilot](SPECIES_ENGINE_PRESENCE_PROTOCOL.md)
uses the same fixed blank candidates without backfilling. 31 images retrieved;
22 visibly empty, 9 unclear. Each retained blank was paired with a reviewed
animal at the same camera location, a different event, chosen by fixed hash
rank. Zero exact duplicate pairs were removed. All 44 images were used only
for training: 21 pairs with a known animal, 1 with an other animal. This
balances location within each binary class, but does not guarantee
illumination equivalence: a descriptive low-chroma screen on the central
75% of resized RGB frames (mean channel range <3) found 10/22 pairs with
different color/low-chroma appearance. That is not a measured day/night
label. The data are small, and labels have only a nonexpert visibility
review, not taxonomic certification.

Numerical parity with scikit-learn was within 4.3e-9 for the three-way
head and 3.6e-9 for the binary head. The new binary training artifact can
be loaded on CPU with the original species ranker. A CLI smoke test on
a **training** blank produced a high coati rank (0.948) and high
unmatched-known score (0.998), but binary presence ranked empty (0.990).
This illustrates the interface, not generalization; no threshold was fit.

## Next science requirement

Test fixed weights on complete camera-matched pairs at held-out WCS
locations, with availability exclusions locked before scores, and include
fresh out-of-scope species and externally sourced negatives. Do not select
thresholds from the external test set. The Brazilian Roboflow v9 source
remains untouched; verify archive access, data origin, grouping and modern
taxonomy before rating an independent Brazilian challenge. No source
images, sensitive location IDs, image paths, or raw private reviews are
published. Numeric model artifacts and aggregate metrics are published
for research reproducibility, not automatic deployment.

The COCO export page for [São Paulo v9](https://universe.roboflow.com/brazilian-wildlife-trail-cams/fauna-do-interior-de-sao-paulo/dataset/9/download/coco)
was inspected on December 25. Its download dialog requires login or a free
account. No account was created, archive downloaded, or image inspected;
do not infer usable metadata or rights beyond the public listing.
