# Prototype validation (2026-12-22)

Environment used: Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, scikit-learn 1.8.0.
CPU only, seed 42. 200 synthetic training images; 160 test images;
80 from declared training cameras and 80 from a separate simulated camera where the
background-label association is deliberately reversed.

| Classifier | Seen camera accuracy | Held-out camera accuracy |
|---|---:|---:|
| Whole image logistic regression | 100% | 0% |
| Thresholded foreground control | 100% | 100% |

Group overlaps detected: 2; cross-split event and exact decoded-pixel overlaps: 0.
The whole-image classifier retains 100% accuracy when the foreground is masked in seen
cameras; its performance falls to 82.5% with the background masked in seen cameras.
In the held-out camera, removing the background recovers 50% accuracy, not 100%.
The control loses 50 percentage points when the foreground is masked, while retaining
100% when the background is masked. These are measured synthetic results, not wildlife
results. The intentionally exaggerated correlation is designed to test the audit method.
The foreground control is not a general-purpose model.

Nine unittest checks passed, including geometry, control area and reproducibility,
cross-split overlap, missing training metadata, paired missing controls, manifest validation,
predictor validation, macro-F1 and the controlled shortcut benchmark.

Public-release gate: validate independently on actual images with known training splits,
check dataset and model permissions, improve uncertainty estimates, choose a public license,
check package/project name, review code/security and write a reproducible real-data case study.
