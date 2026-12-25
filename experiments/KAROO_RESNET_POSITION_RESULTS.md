# Karoo controlled position diagnostic: frozen ResNet50

Protocol: [locked before inference](KAROO_RESNET_POSITION_PROTOCOL.md). [Aggregate JSON](KAROO_RESNET_POSITION_METRICS.json). [Raw-pixel comparator](KAROO_POSITION_RESULTS.md).

All 240 source JPEGs exactly matched the prior byte and decoded-pixel preflight; zero cross-location candidates were found by that preflight. The frozen ResNet50 (ImageNet1K V2, weight hash in the JSON) used the original torchvision resize-to-232 and center-crop-to-224 preprocessing. StandardScaler and logistic regression were fitted only on the original 30 training events, with no fitting to padded or shifted data. The unpadded mean-frame-probability accuracy **and confusion counts** reproduced the previous result: 100% training, 90% known-camera test, 75% unseen-camera test. Pretraining overlap remains unknown.

All 150 test frames in 50 events completed the locked five-position comparison plus repeated center (900 calls); the maximum repeated-center class probability difference was exactly zero. Independent NumPy calculations agreed on all aggregates. The raw-pixel experiment was rerun through the extended harness and reproduced the published JSON byte-for-byte (SHA-256 `21d78729379fb8d6c207d5e57209fb3d51ca6d79f75c37956d3f0fdaf8583ee4`).

## All test events (50)

| Position | ResNet50 accuracy | ResNet50 prediction changes | ResNet50 signed true-label change | ResNet50 mean absolute true-label change | Raw accuracy | Raw prediction changes |
|---|---:|---:|---:|---:|---:|---:|
| Center | 74% | 0% | +0.00 pp | 0.00 pp | 58% | 0% |
| Left | 74% | 8% | +1.40 pp | 6.23 pp | 60% | 22% |
| Right | 68% | 10% | -3.15 pp | 9.11 pp | 48% | 14% |
| Up | 68% | 6% | -5.88 pp | 10.02 pp | 62% | 24% |
| Down | 74% | 8% | +3.38 pp | 8.25 pp | 58% | 12% |

## Known-camera events (10)

| Position | ResNet50 accuracy | ResNet50 prediction changes | ResNet50 signed true-label change | ResNet50 mean absolute true-label change | Raw accuracy | Raw prediction changes |
|---|---:|---:|---:|---:|---:|---:|
| Center | 80% | 0% | +0.00 pp | 0.00 pp | 60% | 0% |
| Left | 80% | 20% | -4.05 pp | 13.66 pp | 70% | 10% |
| Right | 70% | 10% | -3.54 pp | 10.35 pp | 40% | 20% |
| Up | 70% | 10% | -7.49 pp | 14.09 pp | 50% | 10% |
| Down | 80% | 20% | +8.67 pp | 13.98 pp | 60% | 20% |

## Unseen-camera events (40)

| Position | ResNet50 accuracy | ResNet50 prediction changes | ResNet50 signed true-label change | ResNet50 mean absolute true-label change | Raw accuracy | Raw prediction changes |
|---|---:|---:|---:|---:|---:|---:|
| Center | 72.5% | 0% | +0.00 pp | 0.00 pp | 57.5% | 0% |
| Left | 72.5% | 5% | +2.76 pp | 4.37 pp | 57.5% | 25% |
| Right | 67.5% | 10% | -3.05 pp | 8.80 pp | 50% | 12.5% |
| Up | 67.5% | 5% | -5.48 pp | 9.01 pp | 65% | 27.5% |
| Down | 72.5% | 5% | +2.05 pp | 6.82 pp | 57.5% | 10% |

## Interpretation

The ResNet50 pipeline was less sensitive than the raw-pixel comparator by prediction-change rate on all test events for every shift (6–10% versus 12–24%). That does not make it position-invariant: shifting right or up reduced all-test accuracy from 74% to 68%; on unseen cameras, from 72.5% to 67.5%. For left and down, accuracy stayed at 80% on the ten known-camera events while two of ten predictions changed. Unchanged aggregate accuracy can conceal individual outcome changes. The samples are small, especially the known-camera group.

No source pixels are lost in canvas composition, but the pretrained ResNet50 transform subsequently resizes and center-crops the canvas. Horizontal and vertical displacements can change which image content and gray border survive that crop. The raw model has a different preprocessing pipeline (whole-canvas bilinear resize); the observed contrast is between complete pipelines and cannot be attributed solely to architecture or animal location. Padding can create artificial inputs; the centered padded reference is not the original unpadded photo. These are descriptive results from a reused, previously screened cohort, not independent validation, significance testing, a claim of shortcut causation, or Finder's classification accuracy. Event labels are not verified frame-level truth.

## Reproduce

With the exact same local cohort and preflight, published protocol runtime versions and pinned weights:

```sh
python experiments/karoo_position_evaluate.py --directory runs/karoo --output runs/karoo/resnet-position-results.json --model resnet50_frozen
```

This writes aggregate results and a private manifest. Do not publish source photographs, coordinates, event IDs or per-event predictions. The default raw-pixel command is unchanged.
