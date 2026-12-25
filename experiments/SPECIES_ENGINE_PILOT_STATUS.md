# Species engine pilot: real-data preflight

The first implementation of Finder-owned species identification is in the experimental branch. The registered independent benchmark remains blocked. A separate [training-only development head](SPECIES_ENGINE_TRAINING_ONLY_HEAD.json) is now fitted; it is **not a validated species classifier**.

- Selected and retrieved 410 licensed WCS camera-trap photographs, one per event, from 273 disjoint official location groups. All six target labels are represented. No Brazil camera sites are asserted.
- All 410 files decoded with the expected metadata dimensions. The complete 47,944 cross-split comparison screen found zero exact-byte and zero exact-decoded-pixel duplicate groups. dHash found 411 candidates; SIFT/homography found 1,076; the union is 1,463. Candidate evidence is **not** proof of duplication; repeated camera background, branding and timestamps can generate false positives. These pairs remain unresolved.
- Reviewed the 410 full-image/crop contact sheet entries before any model predictions. Non-expert visual screening retained 283 animal images and 34 apparently empty images; 90 were unclear/obscured, two had possible label mismatch and one showed multiple individuals. One source-labeled coati visibly resembled a deer instead. These exclusions are not taxonomic expert annotations. Empty frames span different environments; they are not a matched habitat-control cohort.
- The amended minimum failed: only three visibly eligible ocelot validation events (minimum four). The fail-closed training gate correctly refused fitting. No accuracy, confidence, or model quality claim is justified.
- An offline inference entry point and non-executable numeric model head format are implemented. The actual upstream MobileNet checkpoint was hash-verified, and a synthetic image produced a reproducible 576-feature vector. A **synthetic, untrained** head returned the expected abstention. These are engineering checks, not evidence of species recognition.

The next evaluated pilot must preregister a revised metadata/quality selection before calibrated fitting and held-out inference. Use broader reviewed reserve cohorts, verify more negative examples from the same biome/camera conditions, and adjudicate candidate pairs or explicitly remove their endpoints without model scores. Do not relax the failed gate or report species recognition from the synthetic smoke test.

Private photographs, locations, IDs, per-photo decisions and manifests are not published. Aggregate results and source hashes: [selection](SPECIES_ENGINE_SELECTION.json), [preflight](SPECIES_ENGINE_PREFLIGHT.json), [protocol](SPECIES_ENGINE_PILOT_PROTOCOL.md). WCS data attribution: Wildlife Conservation Society via [LILA BC](https://lila.science/datasets/wcscameratraps), CDLA Permissive 1.0. The pinned generic ImageNet backbone is from [Torchvision MobileNetV3](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html); its original checkpoint is not redistributed.

## Reproduction (blocked independent benchmark)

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

These are metadata ceilings, not reviewed animal photographs. The source labels armadillos at an unknown taxon level and has no confirmed crab-eating raccoon category, so it cannot supply a full six-target benchmark. Consider it for an independently preregistered external challenge or a bounded extra validation cohort, after verifying corresponding scientific taxonomy. Do not use its image labels as boxes. The original WCS independent calibration remained blocked; the separate training-only head is frozen and any new protocol must be locked before inference.

The TropiCam-AI archive includes Brazilian camera-trap imagery but lists CC BY-NC 1.0, and the current iNaturalist platform terms prohibit commercial AI training. Neither source is automatically cleared for a generally reusable Finder model; avoid ingesting them until the intended downstream licensing is resolved. No photographs from either source were accessed.

## First actual fitted head (engineering-only)

Under the separate [train-only protocol](SPECIES_ENGINE_TRAINING_ONLY_PROTOCOL.md), fit 156 real reviewed training photographs (26 per class), covering 125 source location groups. No validation or test image was used to fit the head; no validation/test predictions were generated. The numeric head is 95,858 bytes, SHA-256 `7cc91c0a4c3567fdcedc33c53be053a5586255df2f4c4b5dc50c62bb3bc87442`. Serialized scores agreed with the fitted estimator to a maximum absolute deviation of approximately 6.51e-9 on the training features (serialization check, not model performance). Extraction and fitting took about 7.35 seconds on the cloud CPU; runtime on Gabriel's computers is not measured.

The actual CLI produced a ranked candidate on an in-sample animal photo and also produced a confident-looking score on random noise (85.4% for the highest closed-set candidate). **Both abstained**, as intended. This is precisely why the artifact must not be accepted as a calibrated species recognizer. It always returns `scientific_name: null` and a top-k list marked unvalidated until a separate independently evaluated engine exists.

See [model artifact](SPECIES_ENGINE_TRAINING_ONLY_HEAD.json), [aggregate training-only results](SPECIES_ENGINE_TRAINING_ONLY_METRICS.json), and [Portuguese test instructions](../docs/SPECIES_ENGINE.pt-BR.md).

## Overlay diagnostic

The preregistered [top/bottom 12% diagnostic](SPECIES_ENGINE_DUPLICATE_DIAGNOSTIC_PROTOCOL.md) completed every cross-split pair. The 1,076 unmasked SIFT candidates dropped to zero with the exclusions; none survived and no new candidates appeared. But 87 of 370 annotated animal boxes intersected these regions. This is evidence that raster borders strongly influence the geometry search, not that all candidates were false positives. Do not automatically accept masked-away candidates or remove animal evidence; the dHash queue is unchanged. [Aggregate diagnostic](SPECIES_ENGINE_DUPLICATE_DIAGNOSTIC.json).

An independent repeat of the same training-only command in a fresh output directory produced a byte-identical numeric head with the same SHA-256. This is implementation reproducibility on this environment, not replication across hardware or a species accuracy estimate.

## First external ranking challenge

The frozen training-only head has now completed a separate four-overlapping-species
Orinoquía ranking evaluation. On 33 reviewed known animals it ranked 20/33
(60.6%) first and 29/33 (87.9%) in the top three. It also assigned very high
closed-set scores to unknown animals and empty photos; it remains abstaining.
The original six-species WCS calibration gate is still blocked. The external
results do not establish automatic identification or Brazil performance.

[External protocol](SPECIES_ENGINE_EXTERNAL_PROTOCOL.md) ·
[Results and limitations](SPECIES_ENGINE_EXTERNAL_RESULTS.md).
