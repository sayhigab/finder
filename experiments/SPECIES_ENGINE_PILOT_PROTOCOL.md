# Finder species engine: preregistered first pilot

Status: protocol and metadata feasibility only. This branch explores a Finder-owned identification engine, not a new public stable release. The existing independent model-audit commands remain unchanged.

## Objective and scope

Build an offline, CPU-capable photographic classifier with a Finder-trained head and versioned model artifact, then expose top-k candidate taxa and an abstention outcome through a local command. Use a generic ImageNet-pretrained MobileNetV3-Small visual encoder (pinned artifact, see `evaluate_swg.py`), not a wrapper around another species identification service. Credit upstream weights, code and data; the specialized fitted head is ours, the original encoder is not. First assess six named Neotropical mammal categories that occur in the Atlantic Forest; the training and test imagery are not guaranteed to be from that biome. This is not a general biodiversity recognizer, a human expert substitute, or a validated phone-photo model.

## Source feasibility (metadata only)

[WCS Camera Traps, LILA BC](https://lila.science/datasets/wcscameratraps) supplies per-image/sequence annotations and an official location-disjoint split under CDLA Permissive; the page states that humans have been omitted from the available image files. Consult the [license](https://cdla.dev/permissive-1-0/) and retain attribution and source provenance. Do not retrieve humans, reveal exact locations or publish photographs, raw event IDs or individual predictions. Keep only aggregate results and licensed derived model artifacts after review. The checked box metadata contains 298,725 image rows and 429,482 box annotation rows, all marked image-level. Country-code inventory had **no Brazil rows**, so this pilot cannot claim validation in Brazil or the Atlantic Forest. The location split defines 2,507 train, 313 validation and 314 test location identifiers; the three lists have zero overlap.

Pinned source files (SHA-256):

- [Species list](https://storage.googleapis.com/public-datasets-lila/wcs/wcs_specieslist.csv): `a182fc01be825e4bd5b5166b5cc6f257fdc707638fd6cb89d46280785d904358`
- [Box annotations with classes](https://storage.googleapis.com/public-datasets-lila/wcs/wcs_20220205_bboxes_with_classes.zip): `59f5e0b7774ea35a2fd250fbdb05d493a7738602aa1450ccfbaa8d7f5147b382`
- [Official location splits](https://storage.googleapis.com/public-datasets-lila/wcs/wcs_splits.json): `c5fda786e263ef536d338d70d9f1dade9e24998770dc97538de9eb008e825c8f`

The following source-label categories are fixed before accessing image bytes or predictions. Counts are preliminary event availability (unique location/sequence pairs), derived from metadata rows with one image-level box, finite positive in-bounds XYWH (floating-point tolerance 1e-8 pixel), noncorrupt image, assigned official location, and one matching species label. Nine source sequence IDs occur in more than one group or label among these eligible rows; no such sequence spans splits in the preliminary check. Exclude conflicted or unassigned sequence IDs in the final strict preflight. These counts are not final evaluation support.

| Source taxon label | Train events | Validation events | Test events |
|---|---:|---:|---:|
| Cuniculus paca | 634 | 116 | 107 |
| Dasypus novemcinctus | 229 | 26 | 26 |
| Eira barbara | 207 | 18 | 17 |
| Leopardus pardalis | 748 | 110 | 62 |
| Nasua nasua | 94 | 13 | 15 |
| Procyon cancrivorus | 104 | 15 | 34 |

The source taxon strings must not be silently upgraded to revised taxonomic concepts. Document taxonomy verification separately. Counts are metadata evidence, not evidence that these species appear in every photograph.

## Fixed initial design

- Use official location groups as train/validation/test; exclude missing group, missing or conflicted sequence, corrupt image, ambiguous/multiple class or box. Check unique image IDs, all bounds, and disjoint sequences and groups. Select one deterministic frame per eligible event by SHA-256 ordering with a fixed seed (`finder-species-pilot-v1`). Select 40 train, 10 validation and 10 test events per class, at most 3 train events and 2 validation/test events per location per class. Stop and record a protocol amendment before predictions if support is insufficient; do not silently replace data or choose classes by accuracy. Verify decoded image geometry, cross-split exact and near-duplicate screening before fitting; stop for any unresolved candidate or licensing problem. Publish provenance hashes and aggregate counts only.
- Primary input is one full photograph with a single annotated animal; boxes are used for eligibility and diagnostic crops/masks only. Verify ground truth in the selected images; do not treat an event tag as proof of a visible animal. Never pass location, timestamp or filename to the classifier. Keep model preprocessing identical during fit and inference (upstream ImageNet weights transform). Frozen MobileNetV3-Small features, mean/scale learned on train only, logistic regression C=1, max_iter=1000, seed 42. Compare against class-frequency and existing raw-pixel baselines. Do not fit with validation/test images. Persist non-executable numeric weights, exact preprocessing metadata, label order, hashes and provenance; refuse unknown schema and inconsistent dimensions or nonfinite parameters.
- Use validation for an explicit abstention rule only. Unknown-animal validation labels: Dasyprocta punctata and Pecari tajacu. Unknown test labels: Tapirus terrestris and Tayassu pecari. Select 10 eligible independent events for each unknown species in its respective partition, same group/sequence rules; exclude known-class sequences and humans. Include separate empty-frame validation/test cohorts if the pinned class metadata supports verified empty frames; preregister the exact source digest and fixed quota before looking at them. Avoid supplying exact sensitive locations. If unknown/empty checks lack support, do not describe scores as calibrated open-set reliability.
- Validation threshold: select the highest-coverage max-softmax cutoff from a fixed grid 0.50, 0.55, ..., 0.95, 0.99, whose accepted known predictions have at least 90% observed precision and whose unknown acceptance is at most 10%; ties choose the stricter cutoff. If no threshold passes with nonzero accepted known support, abstain for all and report the failure. Record support and small-sample uncertainty. Never choose threshold on test. The threshold is a limited validation heuristic, not a probability guarantee.
- Held-out reporting: event-level top-1/top-3 and per-class accuracy, macro accuracy, confusion counts, known coverage/accepted accuracy, false acceptance of each unknown/empty cohort, latency and artifact size on CPU. Report all failures; no claim that the six-species closed-set task covers all species. Audit positional, background and split leakage sensitivity with the existing Finder core on supported inputs, with matched controls where possible.
- First integration gate: end-to-end local training, serialized model, reproducible prediction from an image path and explicit unknown result, unit/regression/installed-package tests. Keep the main branch stable until meaningful validation; expand classes using additional independently licensed photos and observer/site-level splits only after the initial pilot.

### Empty-frame extension (before any image access)

Class metadata: [WCS class annotations](https://storage.googleapis.com/public-datasets-lila/wcs/wcs_camera_traps.json.zip), SHA-256 `bf5f1591fcb16c9fb7627e3cb6579fd791a9923a0ecee5d0e3d18097877a513d`. Select 20 empty events each in validation and test (maximum two per location per partition), from sequences whose entire available class metadata is exclusively labeled empty, with no human/non-empty evidence in either metadata source. The source mixes image and sequence labels; per-frame emptiness must also be visually checked, never inferred from missing observations. Apply the same deterministic frame selection, exact/near-duplicate controls and review gate. For threshold selection require at most 10% accepted empty frames *separately* from the unknown-animal acceptance rule. No eligible replacement after model predictions; unresolved images or inadequate support require a protocol amendment first. Strict sequence consistency is checked against both full class and box metadata, not only selected records.

### Metadata-only quota amendment (before photo access or inference)

The stricter joint class/box sequence check found capped validation support of 8 for `dasypus novemcinctus`, 6 for `eira barbara`, 7 for `nasua nasua`, and 8 for `procyon cancrivorus`; `eira barbara` has 9 capped test events. To retain all six species and balance the benchmark without relaxing evidence or location caps, use **40 train, 6 validation, 9 test events per known class**. Unknown and empty quotas are unchanged. This reduces statistical precision: observed acceptance precision on 36 known validation events is descriptive, not a guarantee. This amendment is based exclusively on metadata availability, before image downloads, fits or predictions. Record a failure if any amended quota cannot be filled.
