# Karoo controlled position diagnostic: whole-frame ResNet50

[Preregistered protocol](KAROO_RESNET_FULL_FRAME_PROTOCOL.md) · [Aggregate metrics](KAROO_RESNET_FULL_FRAME_METRICS.json) · [Cropped comparator](KAROO_RESNET_POSITION_RESULTS.md).

All 240 JPEGs in 80 events matched the archived screening fingerprints, with no cross-location candidates under the original screening. The original cropped ResNet50 feature extractor, weight digest, StandardScaler and logistic regression trained on the 30 original training events reproduced the previous accuracy and confusion counts. The raw and cropped position experiment outputs were independently regenerated through the extended harness and matched their published JSON byte-for-byte. The alternate inference transform omits center cropping, producing 300×232 instead of 224×224 inputs, with identical resize, antialiasing and normalization. A synthetic edge-stripe test verified that cropping the whole-frame tensor exactly reproduces the original transformed tensor. The fitted classifier head was not changed.

The alternate unpadded accuracy was already lower: 60% training, 60% known-camera test and 57.5% unseen-camera test, compared with 100%, 90% and 75% using the original cropped transform. This is a distribution shift relative to the head's training inputs, **not** a newly fitted whole-frame classifier. The centered padded input is also distinct from an unpadded image.

All 150 test frames (50 events) completed five positions and repeated center: 900 calls, no repeat-center probability difference, all event aggregates independently cross-checked with NumPy. The following table entries give whole-frame / original cropped pipeline; changes and true-label probability differences are calculated relative to each pipeline's own centered padded input.

## All test events (50)

| Direction | Accuracy | Accuracy difference (pp) | Prediction change | Mean signed true-label change (pp) | Mean absolute true-label change (pp) |
|---|---:|---:|---:|---:|---:|
| Center | 62% / 74% | +0.00 / +0.00 | 0% / 0% | +0.00 / +0.00 | 0.00 / 0.00 |
| Left | 62% / 74% | +0.00 / +0.00 | 8% / 8% | -0.37 / +1.40 | 5.30 / 6.23 |
| Right | 54% / 68% | -8.00 / -6.00 | 12% / 10% | -2.98 / -3.15 | 7.22 / 9.11 |
| Up | 52% / 68% | -10.00 / -6.00 | 14% / 6% | -8.48 / -5.88 | 13.12 / 10.02 |
| Down | 54% / 74% | -8.00 / +0.00 | 16% / 8% | -3.11 / +3.38 | 8.89 / 8.25 |

## Known-camera events (10)

| Direction | Accuracy | Accuracy difference (pp) | Prediction change | Mean signed true-label change (pp) | Mean absolute true-label change (pp) |
|---|---:|---:|---:|---:|---:|
| Center | 50% / 80% | +0.00 / +0.00 | 0% / 0% | +0.00 / +0.00 | 0.00 / 0.00 |
| Left | 50% / 80% | +0.00 / +0.00 | 20% / 20% | +2.53 / -4.05 | 11.28 / 13.66 |
| Right | 50% / 70% | +0.00 / -10.00 | 20% / 10% | -4.78 / -3.54 | 14.53 / 10.35 |
| Up | 50% / 70% | +0.00 / -10.00 | 20% / 10% | -6.91 / -7.49 | 18.51 / 14.09 |
| Down | 60% / 80% | +10.00 / +0.00 | 30% / 20% | -0.78 / +8.67 | 17.41 / 13.98 |

## Unseen-camera events (40)

| Direction | Accuracy | Accuracy difference (pp) | Prediction change | Mean signed true-label change (pp) | Mean absolute true-label change (pp) |
|---|---:|---:|---:|---:|---:|
| Center | 65% / 72.5% | +0.00 / +0.00 | 0% / 0% | +0.00 / +0.00 | 0.00 / 0.00 |
| Left | 65% / 72.5% | +0.00 / +0.00 | 5% / 5% | -1.10 / +2.76 | 3.80 / 4.37 |
| Right | 55% / 67.5% | -10.00 / -5.00 | 10% / 10% | -2.53 / -3.05 | 5.40 / 8.80 |
| Up | 52.5% / 67.5% | -12.50 / -5.00 | 12.5% / 5% | -8.87 / -5.48 | 11.78 / 9.01 |
| Down | 52.5% / 72.5% | -12.50 / +0.00 | 12.5% / 5% | -3.69 / +2.05 | 6.76 / 6.82 |

## Interpretation and limitations

Sensitivity persisted even without subsequent center cropping. For all 50 events, shifting up reduced whole-frame accuracy from 62% to 52%, while 14% of event predictions changed and the mean absolute true-label probability change was 13.12 percentage points. For 40 unseen-camera events, shifting up or down reduced accuracy from 65% to 52.5%. The left shift retained 62% aggregate accuracy while changing 8% of predictions. Thus cropped-away content is not necessary for position sensitivity in this particular frozen-weight, fixed-head intervention.

Removing the crop **did not improve this pipeline** on these inputs; the centered accuracy and original unpadded accuracy dropped, and prediction changes were equal or greater for all-test shifts compared with the cropped comparator. Some absolute score changes were smaller, however. Do not interpret this as general superiority of cropping: field of view, spatial feature statistics and input shape changed together, and the head was fitted on cropped features. A separately preregistered, training-only whole-frame fit on independent data would be needed to evaluate a deployed whole-frame model. Artificial padding and subsequent resizing remain limitations. The result does not quantify causal crop effects or identify the animal versus the background; it cannot establish statistical significance, independent generalization or Finder accuracy. Camera/event support is small and pretraining overlap is unknown.

## Reproduce

After materializing and screening the locked cohort, use the same pinned software/weights from the prior protocol:

```sh
python experiments/karoo_position_evaluate.py --directory runs/karoo --output runs/karoo/resnet-full-frame-results.json --model resnet50_frozen --whole-frame
```

The runner refuses a changed comparator digest or cohort and writes a private manifest and aggregate JSON. Keep source photos, locations, event IDs and individual predictions private. The original command is unchanged.
