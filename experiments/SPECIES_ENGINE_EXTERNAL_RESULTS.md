# First frozen-head external ranking results

The first Finder-trained head was evaluated on the separate Orinoquía
camera-trap collection (Colombia). This is **not a calibrated species
identification product**, nor a result for Brazil. The experiment was
[preregistered](SPECIES_ENGINE_EXTERNAL_PROTOCOL.md); the frozen 156-photo
training-only head was not changed, and its threshold remains null.
The six-way ranking includes all six WCS labels, although only four
could be mapped at species level to this external collection.

## Cohort and integrity

- 155 photos retrieved and decoded from 155 source-declared events and
  47 locations, chosen from expert-labelled source metadata before scores.
- 240 WCS training-candidate images reconstructed and retrieved from the
  original deterministic selection, including the 156 training subset.
  The original private hashes were not retained across environments, so
  identity to the original image bytes cannot be independently confirmed.
- All 37,200 cross-source image pairs screened: zero exact byte/pixel
  matches and zero geometric candidates; four dHash candidates, four
  external endpoints excluded. This screen cannot prove physical site or
  pretraining independence.
- Non-expert visibility review before scoring: 48 visibly consistent
  animal photographs, 21 apparently empty; 84 unclear/obscured and two
  showing multiple animals excluded. Of the 69 visually eligible,
  one overlapped a cross-source candidate. No review decision was changed
  after scoring. Retained: 33 in-head animals, 14 out-of-head animals,
  21 empty photographs. The preregistered support gate passed.
  The study's screening favors sufficiently visible animals and cannot
  be interpreted as full camera-trap-stream accuracy.

## First ranking performance

| Source species | Reviewed events | Top 1 correct | Top 3 contains label |
|---|---:|---:|---:|
| Paca (*Cuniculus paca*) | 7 | 4 | 6 |
| Quati (*Nasua nasua*) | 7 | 5 | 6 |
| Irara (*Eira barbara*) | 10 | 9 | 10 |
| Jaguatirica (*Leopardus pardalis*) | 9 | 2 | 7 |
| **Total** | **33** | **20 (60.6%)** | **29 (87.9%)** |

The six-class uniformly random references are 16.7% top 1 and 50%
top 3. These are trivial baselines, not competing trained classifiers.
Mean per-class top-1 accuracy was 60.2%; equal-location-weighted
accuracy was 67.8% across 22 source locations containing retained known
animals. Only two of nine jaguatirica photos ranked the correct class
first, and four ranked paca first. The study is small and deliberately
restricted; these rates are descriptive, not generalization guarantees.
CPU feature extraction, scoring and abstention checks on 68 retained
photos took 2.69 seconds in the cloud environment, excluding model
initialization, retrieval, review and duplicate screening. Not a
measurement on Gabriel's computers.

## Why the engine is not ready for automatic identification

| Fixed maximum-score diagnostic | Known accepted / correctly ranked | Unknown falsely accepted | Empty falsely accepted |
|---|---:|---:|---:|
| 0.50 | 32/33 / 19 | 13/14 | 21/21 |
| 0.80 | 17/33 / 11 | 10/14 | 12/21 |
| 0.90 | 12/33 / 10 | 6/14 | 9/21 |
| 0.95 | 7/33 / 6 | 4/14 | 7/21 |

These are counterfactual diagnostics only; the CLI actually accepted
**zero** photos. The maximum score for an unsupported animal was
0.99994 and for an empty frame 0.99609. A closed-set softmax value
is not confidence in the presence of a known species. Even the most
restrictive of these preregistered cuts fails to reject enough negatives.
No cutoff was selected.

Next: separately preregister development data for animal detection/crop
versus full image, empty and unsupported species exposure, and an
open-set rejection head. Preserve this external challenge as a historical
benchmark, not fresh independent evidence for a model whose development
is informed by these scores. Reserve a new, untouched external cohort
for the next model. Keep all inference local. The existing Finder
audit can then examine own-model background dependence.

## Reproduce

Use the source archive and taxonomy CSV from the protocol, the original
WCS selection from the pinned source, and the MobileNet checkpoint named
in the training-only protocol. For instance:

```sh
python experiments/species_external_selection.py --archive runs/species-orinoquia/source.zip --taxonomy runs/species-orinoquia/taxonomy.csv --output runs/species-external-selection
python experiments/species_external_media.py --selection runs/species-external-selection/selection.json --wcs-selection runs/species-selection/selection.json --output runs/species-external-media
```

Perform the prescribed photo review manually, using the generated contact
sheets before prediction. Write a private JSON review with
`selection_sha256`, `screen_sha256` (SHA-256 of
`private-screen.json`), `completed_before_predictions: true`, and one
`photo_decisions` entry per selected row, from the enumerated values in
`species_external_evaluate.py`. Do not invent approvals and do not copy
the reported aggregate decisions as individual labels. Then run:

```sh
python experiments/species_external_evaluate.py --selection runs/species-external-selection/selection.json --media runs/species-external-media --review runs/species-external-media/photo-review.json --head experiments/SPECIES_ENGINE_TRAINING_ONLY_HEAD.json --backbone runs/species-wcs/mobilenet_v3_small-047dcff4.pth --output runs/species-external-media/metrics.json
```

Selection, aggregate [screen](SPECIES_ENGINE_EXTERNAL_SCREEN.json) and
[metrics](SPECIES_ENGINE_EXTERNAL_METRICS.json) are published. Private
pictures, camera identifiers, exact paths and per-image records are not.
A fresh visual review can differ; the original review digest records
this run, not agreement by another reviewer.

Data: [Orinoquía Camera Traps](https://lila.science/datasets/orinoquia-camera-traps/),
CDLA Permissive; Vélez et al. (2023),
[Methods in Ecology and Evolution](https://doi.org/10.1111/2041-210X.14044).

Re-running the frozen evaluator against the identical screened files and
bound review reproduced every published aggregate metric exactly except the
elapsed inference time (2.69 versus 2.86 seconds). This establishes a repeat
on the same CPU environment, not independent replication.
