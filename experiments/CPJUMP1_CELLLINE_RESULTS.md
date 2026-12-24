# Trained two-channel microscopy pilot

**Result:** Finder audited a fitted classifier on actual CPJUMP1 images from
eight physical plates. This tests the audit software, not a new biological
classifier. Selection and fitting were locked in the
[protocol](CPJUMP1_CELLLINE_PROTOCOL.md) before obtaining image bytes
([public protocol commit](https://github.com/sayhigab/finder/commit/fbf0e288ad5d92eb663f34dc09c705578ff92adb)).
The audit did not tune the experiment after evaluation.

## Cohort and fit

64 CC0 TIFF objects (145,184,458 bytes), each native uint16 1080×1080; 32
sites across 32 wells, four wells per plate. Exactly 64 distinct decoded
channel images; no cross-partition exact channel-image duplicates. A549 and
U2OS each have two training and two testing plates, with eight sites per class
per partition. Every plate has Compound/24h metadata and belongs to the same
declared primary batch. Two spatial intensity means (channel IDs 2 and 5)
are the only learned features; standardization and logistic regression were
fit only on training wells. No prior model, perturbation label, mask,
image resizing, or learned normalization from test images was used.

| Split | Plates | Sites | Correct | Accuracy | Mean of plate accuracies |
|---|---:|---:|---:|---:|---:|
| Train | 4 | 16 | 14 | 87.5% | 87.5% |
| Held-out plates | 4 | 16 | 16 | 100% | 100% |

Confusion matrices (rows observed, columns predicted; A549 then U2OS):
train `[[6,2],[0,8]]`, held out `[[8,0],[0,8]]`.
These are **the baseline classifier's scores, not Finder accuracy**.
There are only four held-out plates; the site count is not the number of
independent experimental replicates. All selected A549 acquisitions precede
all selected U2OS acquisitions chronologically in the public listing. Thus
cell line and acquisition order remain confounded even with a plate-held-out
split. The model uses only mean fluorescence: a perfect score in this tiny
cohort is compatible with intensity or acquisition artifacts, not proof of
morphological recognition or generalization to another study.

## Paired replacement audit

Original class frozen; each channel is independently set to zero raw counts.
All 128 calls (32 originals, 32 unchanged repeats, 64 variants) completed.
Maximum unchanged-repeat probability drift was zero; there were no exact
top-score ties or unchanged replacements. The independent tifffile decoder
and scikit-learn reference agreed with Finder's input/ONNX probabilities across
64 class values (maximum absolute error 9.56e-9) and all 64 paired original-class
probability changes (maximum absolute error 1.53e-8), below the fixed 1e-5
tolerance. Both English ONNX and Portuguese ablation reports rendered;
the CLI ablation source fingerprint and per-split summaries matched exactly.

| Split | Channel | Mean drop (percentage points) | Mean absolute drop (pp) | Drops / gains | Top-class flips |
|---|---|---:|---:|---:|---:|
| Train | 2 / Alexa568 | 13.69 | 47.55 | 6 / 10 | 6/16 |
| Train | 5 / Hoechst33342 | −0.41 | 1.56 | 6 / 10 | 0/16 |
| Test | 2 / Alexa568 | 28.24 | 54.58 | 8 / 8 | 8/16 |
| Test | 5 / Hoechst33342 | −0.39 | 1.40 | 8 / 8 | 0/16 |

A gain is a negative drop. Equal well and site counts here give the same
well-balanced and site-balanced means. The first channel had much greater
replacement sensitivity in this particular fitted model. It is not a
biological importance ranking: an all-zero intensity channel is
out of distribution, and the acquisition-order confound is unresolved.
A separate, independently acquired cohort with randomized or interleaved
acquisition order would be needed before comparing cell-line recognition.

## Reproduce locally

Install Finder with `pip install ".[demo,microscopy-onnx]"`; for the
independent TIFF reference install `tifffile==2026.12.12 imagecodecs==2026.11.11`.
Recorded versions: NumPy 2.3.5, scikit-learn 1.8.0, ONNX 1.24.0,
ONNX Runtime 1.32.0. Create an ignored run directory, with the three pinned
metadata files in its `source/` subdirectory as described in
[CPJUMP1_WELLS_RESULTS.md](CPJUMP1_WELLS_RESULTS.md).

```sh
python experiments/cpjump1_cellline.py lock --directory runs/cellline
python experiments/cpjump1_cellline.py fetch --directory runs/cellline
python experiments/cpjump1_cellline.py train --directory runs/cellline
finder-audit microscopy-onnx --metadata runs/cellline/manifest.csv --contract runs/cellline/contract.json --image-root runs/cellline/local --onnx-model runs/cellline/model.onnx --model-config runs/cellline/config.json --trusted-local-model --output runs/cellline/onnx-audit
finder-audit microscopy-ablation --metadata runs/cellline/manifest.csv --contract runs/cellline/contract.json --image-root runs/cellline/local --onnx-model runs/cellline/model.onnx --model-config runs/cellline/config.json --baseline runs/cellline/baseline.json --max-inferences 128 --trusted-local-model --output runs/cellline/ablation --report-locale pt-BR
```

The lock lists only declared public source objects under the fixed batch.
The acquisition and subsequent training are explicit separate steps. Reuse
the existing lock only if its local fingerprints still match; a new
reproduction should use a new directory. Public bucket contents and
numerical library versions can change. The following fingerprints identify
this execution, not a guarantee of cross-platform bitwise equality:

| Artifact | SHA-256 |
|---|---|
| Selection lock | `ab892e12264834f7e56d545c56c02789f65170772466b39f7e5b3f3d99bfaf66` |
| Manifest | `c3a222cce64e9b1cc2d8cc453a55299691f77c60e07bacda4da71a32952891f8` |
| Object list | `0bba3a8fac385f672f84137bdd1001ea36074ad81e1179951e4558adae045ec5` |
| Ordered source byte hashes (aggregate) | `61111f345870e1a84fbc4de5d87da6b846f878f0c74c4ce73d31dbd40809b592` |
| ONNX model | `3058fcedc4aebaf6e6944c8dfa798f39ee14a5996f5ae8a7d4e5f36442cd8760` |
| Reference aggregate JSON | `bc29bf503c50ad9ff1314a2d713050b734ddcdbd698dc8f682cbe286749173f6` |
| ONNX audit JSON | `98b40e453e4eef4396b2dfc297e47b18cccb02c56a85fe09b933bd0632120bab` |
| Ablation JSON | `2fcfab247ddb3cef3ec58349575f8bd79f39f47416c5f66b8efa60ac9dc522c9` |

No source TIFFs, model weights, private object lists, individual predictions,
or raw well-level features are distributed by Finder.
