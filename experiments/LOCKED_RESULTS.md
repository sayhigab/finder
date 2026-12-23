# New-camera evaluation — measured results (2026-12-23 UTC)

We ran the [locked protocol](CONFIRMATORY_PROTOCOL.md) on 400 eligible Caltech
images from ten cameras not used in the initial pilot. All 400 retained their
predefined roles: 150 training, 50 known-camera test, 200 held-out-camera test.
Every camera/class cell contains the planned sample count. No exact decoded
test duplicate was removed; five declared camera overlaps are intentional for
seen-camera comparison, with zero cross-split selected event overlaps or exact
decoded-pixel overlaps. These exact checks do not exclude near-duplicate
leakage or unknown pretraining exposure.

## Primary result: target not met

| Fixed downstream classifier | Known cameras (n=50) | Held-out cameras (n=200) | Gap (pp) | Held-out macro-F1 | Camera bootstrap interval (descriptive) |
|---|---:|---:|---:|---:|---:|
| Raw-pixel logistic regression | 72.0% | 56.5% | 15.5 | 53.7% | 50.5–66.0% |
| Frozen MobileNetV3 Small + logistic regression | 78.0% | 56.0% | 22.0 | 55.7% | 47.0–66.0% |

Because each camera has equal sample counts, the camera-weighted and pooled
accuracy coincide. The frozen feature baseline did **not** reach the fixed
65% held-out competence target and performed 0.5 percentage points worse
than the raw-pixel baseline there, despite better performance on familiar
sites. The five-camera bootstrap intervals are descriptive, not inference
about the broader camera population. Do not infer a statistically significant
difference between models, a causal visual shortcut, or broad real-world efficacy.

## Paired diagnostic perturbations

All masks and same-area random background controls were feasible on the full
50/200 test subsets. Values are accuracy, in percent.

| Classifier / Camera set | Original | Foreground masked | Background masked | Same-area background control |
|---|---:|---:|---:|---:|
| Raw / known | 72.0 | 74.0 | 54.0 | 48.0 |
| Raw / held-out | 56.5 | 52.0 | 46.5 | 49.0 |
| MobileNet / known | 78.0 | 56.0 | 64.0 | 74.0 |
| MobileNet / held-out | 56.0 | 46.5 | 59.5 | 56.0 |

The frozen baseline lost 9.5 percentage points on held-out cameras when the
foreground was masked, whereas the equal-area background control left accuracy
unchanged. It gained 3.5 points with the entire background masked, a different
size intervention. These patterns warrant follow-up, but distribution shift
from masks, weak baseline performance, possible near duplicates, and the small
number of groups are important competing explanations.

## Perceptual candidate review before predictions

The dHash scan completed across all 400 selected images: 14,271 fingerprint
comparisons, 2,282 candidate pairs (469 same camera, 1,813 across cameras).
The fixed bounded review inspected 27 candidates (including seven zero-distance
cross-camera pairs, ten other cross-camera and ten same-camera pairs) from four
private contact sheets, before fitting/prediction. Distinct infrared scenes
can share a fingerprint and the same-camera candidates can contain different
events with nearly identical backgrounds. No reviewed pair was identified as
an exact image copy; **2,255 pairs remain unreviewed**, and thumbnail checking
does not establish the absence of near duplicates. No candidate was excluded
based on its hash; this preserves the predetermined cohort.

## Reproduce

Source: [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps),
Sara Beery, Grant Van Horn, Pietro Perona, ECCV 2018. Dataset license:
[CDLA-Permissive-1.0](https://cdla.dev/permissive-1-0/). No source photographs,
selected frame manifests, model weights or exact wildlife locations are
redistributed.

The selection requires the published box annotations and group split metadata.
The earlier pilot script downloads and caches those files, or obtain them from
the source page. Recorded SHA-256 values:

- boxes.json: `9cc208db67b7dcf3fa403920c203a416527628f76a6b838371ab654478bf2ea3`
- splits.json: `4deddfc58791124b37db375d45eeccb52d980b40cdd1dbac4881d0aae7ef34b4`

In the project's Python environment, install the optional CPU dependencies
from the official PyTorch index:

```bash
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.7.1 torchvision==0.22.1
python experiments/locked_selection.py --metadata runs/cct-metadata --output runs/locked-selection/selection.json
python experiments/materialize_locked.py --selection runs/locked-selection/selection.json --output runs/locked-data
python experiments/review_candidates.py --manifest runs/locked-data/manifest.csv --output runs/locked-review
```

Review the local contact sheets according to the protocol **before running any
predictions**. Record actual notes and the count of reviewed pairs in
`runs/locked-review/review.json` as `manual_review_notes` and
`reviewed_candidate_count`, and set `review_completed_before_predictions`
to true only after the review. Do not publish the local imagery or private metadata.

```bash
python experiments/evaluate_locked.py --dataset runs/locked-data --review runs/locked-review/review.json --cache runs/torch-cache --output runs/locked-results
```

Environment: Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0,
PyTorch 2.7.1+cpu, TorchVision 0.22.1+cpu; seed 42. MobileNet weights:
`IMAGENET1K_V1`, SHA-256
`047dcff4addef86ea5bc2eff13c9614dc11f47ab1160d0a71a25e7db994f4e1f`.
The official weights use ImageNet-1K pretraining; unknown public-data overlap
is not ruled out. Results verify downstream training/test split, not pretraining.

Output is local HTML and JSON, including metadata and descriptive metrics.
The accompanying `LOCKED_METRICS.json` contains aggregate site/variant metrics
without row-level predictions or source IDs. This result is a negative
competency finding, not a reason to tune on the same held-out sites. Future
model choices need a **new independent evaluation**, more cameras and larger
training data, with any reused comparison labeled exploratory.
