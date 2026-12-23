# Real camera-trap pilot — first baseline, not a success claim

Dataset: [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps),
Sara Beery, Grant Van Horn, Pietro Perona, *Recognition in Terra Incognita*, ECCV 2018.
Source data license [CDLA-Permissive-1.0](https://cdla.dev/permissive-1-0/).
The pilot's local image copies are resized RGB PNG files. Source credits are recorded locally
by the script; the package does not redistribute photographs, original annotations or model weights.

## Reproduce

With the editable package and demo dependencies installed, run:

```sh
python experiments/caltech_pilot.py --metadata runs/cct-metadata --output runs/caltech-pilot
```

This downloads 35 MB of box annotations and a small subset of source images, not the whole
105 GB dataset. It checks camera membership against the published ECCV train/validation
group assignments. This is our own small sampled pilot, not the official CCT20 benchmark.

Seed 42; two classes (opossum and raccoon), balanced by site and split.
Three training cameras, eight independent labeled sequences per species per camera (48 train).
Three previously seen cameras, four distinct sequences per species per camera (24 test).
Three held-out cameras, eight distinct sequences per species per camera (48 test).
One image from each selected sequence; a single annotated object per image.
Training is a logistic regression on 48x48 RGB pixels, no pretraining.
Three camera-group overlaps across the declared train/test rows are intentional for the
seen-camera comparator; no selected sequence or exact decoded-pixel overlaps were detected.
No repeated seed, no hyperparameter tuning on the held-out cases.

## Observed results

| Input | Seen-camera accuracy (n=24) | Held-out accuracy (n=48 unless noted) |
|---|---:|---:|
| Original | 58.3% | 50.0% |
| Foreground masked | 70.8% | 56.2% |
| Background masked | 50.0% | 50.0% |
| Equal-area background control | 62.5% | 53.3% (n=45) |

The binary classes are balanced, so the unperturbed held-out classifier is at chance.
The pilot confirms the end-to-end audit works with real labeled photographs and split metadata.
It does **not** demonstrate a strong wildlife classifier or prove a causal shortcut. The
sample is small, the baseline weak, and masking can introduce artificial distribution shift.
The equal-area control was infeasible for three test images; the JSON computes matched
original scores on that smaller subset. The next experiment needs a stronger model,
more independent camera groups, and event/group-clustered uncertainty before making claims.

## Exploratory follow-up

After seeing the first pilot results, we evaluated two fixed alternative handcrafted
feature sets on the same split, using standardized logistic regression. This is exploratory
reuse of the test set, not independent confirmation or model selection.

```bash
python experiments/feature_pilot.py --manifest runs/caltech-pilot/dataset/manifest.csv --output runs/feature-pilot
```

| Model | Seen cameras (24) | Held-out cameras (48) |
| --- | ---: | ---: |
| Gradient histograms | 75.0% | 37.5% |
| RGB color histograms | 62.5% | 29.2% |

Both show a performance gap, but both perform below chance in the held-out sample.
The result motivates an independently held-out study with more data and a stronger model;
it does not establish the cause of the gap. No further feature selection should use these
same test cameras as if they were untouched. Finder now reports equal-camera accuracy,
while suppressing camera bootstrap intervals for subsets with fewer than five cameras.

## Perceptual candidate scan on the same 120 photographs

The opt-in dHash scan at Hamming distance ≤6 processed all 120 images with
1,453 fingerprint comparisons, finding **154 cross-split candidate pairs**.
Of these, 129 shared a declared camera and 25 crossed declared cameras; 3 had
distance zero. All three distance-zero pairs and the five lowest-distance
cross-camera pairs selected in deterministic order were visually inspected.
The images in these eight pairs were visually distinct, often with similar
background structures or nighttime lighting. This demonstrates why these
matches are review candidates, not confirmed duplicates. No confirmed image
leakage is claimed from this exploratory sample, and we did not review all 154
pairs or estimate the detector's precision. No images are redistributed.
