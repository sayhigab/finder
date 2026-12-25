# Species engine pilot: real-data preflight

The first implementation of Finder-owned species identification is in the experimental branch. It is **not a trained or validated species classifier yet**.

- Selected and retrieved 410 licensed WCS camera-trap photographs, one per event, from 273 disjoint official location groups. All six target labels are represented. No Brazil camera sites are asserted.
- All 410 files decoded with the expected metadata dimensions. The complete 47,944 cross-split comparison screen found zero exact-byte and zero exact-decoded-pixel duplicate groups. dHash found 411 candidates; SIFT/homography found 1,076; the union is 1,463. Candidate evidence is **not** proof of duplication; repeated camera background, branding and timestamps can generate false positives. These pairs remain unresolved.
- Reviewed the 410 full-image/crop contact sheet entries before any model predictions. Non-expert visual screening retained 283 animal images and 34 apparently empty images; 90 were unclear/obscured, two had possible label mismatch and one showed multiple individuals. One source-labeled coati visibly resembled a deer instead. These exclusions are not taxonomic expert annotations. Empty frames span different environments; they are not a matched habitat-control cohort.
- The amended minimum failed: only three visibly eligible ocelot validation events (minimum four). The fail-closed training gate correctly refused fitting. No accuracy, confidence, or model quality claim is justified.
- An offline inference entry point and non-executable numeric model head format are implemented. The actual upstream MobileNet checkpoint was hash-verified, and a synthetic image produced a reproducible 576-feature vector. A **synthetic, untrained** head returned the expected abstention. These are engineering checks, not evidence of species recognition.

The next pilot must preregister a revised metadata/quality selection before fitting. Use broader reviewed reserve cohorts, verify more negative examples from the same biome/camera conditions, and adjudicate candidate pairs or explicitly remove their endpoints without model scores. Do not relax the failed gate or report species recognition from the synthetic smoke test.

Private photographs, locations, IDs, per-photo decisions and manifests are not published. Aggregate results and source hashes: [selection](SPECIES_ENGINE_SELECTION.json), [preflight](SPECIES_ENGINE_PREFLIGHT.json), [protocol](SPECIES_ENGINE_PILOT_PROTOCOL.md). WCS data attribution: Wildlife Conservation Society via [LILA BC](https://lila.science/datasets/wcscameratraps), CDLA Permissive 1.0. The pinned generic ImageNet backbone is from [Torchvision MobileNetV3](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html); its original checkpoint is not redistributed.

## Reproduction (development, no trained head)

Use the four pinned source files from the protocol in a local metadata directory. Install Finder's demo/geometry extras and the compatible PyTorch and Torchvision CPU packages from their official distribution. Run:

```sh
python experiments/species_pilot_selection.py --metadata runs/species-wcs --output runs/species-selection
python experiments/species_pilot_media.py --selection runs/species-selection/selection.json --output runs/species-media
python experiments/species_pilot_review.py --selection runs/species-selection/selection.json --media runs/species-media --output runs/species-media/contact
python -m finder_audit.species_engine --help
```

The training command additionally needs a complete, bound private review and the pinned upstream checkpoint. It intentionally refuses the current insufficient cohort. Do not create synthetic review approvals or distribute a mock head as a trained model.

## Next-source feasibility (metadata only)

[Orinoquía Camera Traps](https://lila.science/datasets/orinoquia-camera-traps/) (Colombia, expert-reviewed photos, CDLA Permissive) is a complementary collection, not a substitute for Brazilian validation. Rechecked the pinned archive from the existing [Orinoquía metadata audit](ORINOQUIA_RESULTS.md). In the fixed 60/20/20 location split, unique sequences with one consistent label and a cap of four train / three validation or test events per location support the following overlapping WCS target categories:

| Source category | Train capped events | Validation capped events | Test capped events |
|---|---:|---:|---:|
| spotted_paca | 68 | 10 | 20 |
| south_american_coati | 86 | 22 | 25 |
| tayra | 25 | 10 | 11 |
| ocelot | 13 | 12 | 9 |

These are metadata ceilings, not reviewed animal photographs. The source labels armadillos at an unknown taxon level and has no confirmed crab-eating raccoon category, so it cannot supply a full six-target benchmark. Consider it for an independently preregistered external challenge or a bounded extra validation cohort, after verifying corresponding scientific taxonomy. Do not use its image labels as boxes. The first WCS cohort has no fitted model; any revised protocol must be locked before inference.

The TropiCam-AI archive includes Brazilian camera-trap imagery but lists CC BY-NC 1.0, and the current iNaturalist platform terms prohibit commercial AI training. Neither source is automatically cleared for a generally reusable Finder model; avoid ingesting them until the intended downstream licensing is resolved. No photographs from either source were accessed.
