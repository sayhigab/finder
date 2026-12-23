# Copydays geometry regression: results

After the prior hash challenge motivated a new representation, we ran the
[fixed geometry regression protocol](COPYDAYS_GEOMETRY_PROTOCOL.md) on the
same pinned INRIA archives (157 originals, 229 strong copies). This is
**regression evidence, not independent validation of the new method**.
The settings were fixed before this geometry run, not calibrated against
its outcomes. No images or parameters were changed after results.

| Method | Returned pairs | Labelled matches | Other-reference hits | Missed labelled copies | Benchmark recall | Benchmark precision |
|---|---:|---:|---:|---:|---:|---:|
| dHash (previous) | 9 | 7 | 2 | 222 | 3.1% | 77.8% |
| pHash (previous) | 5 | 5 | 0 | 224 | 2.2% | 100% |
| Hash union (previous, diagnostic) | 10 | 8 | 2 | 221 | 3.5% | 80.0% |
| SIFT + geometric consistency | 168 | 167 | 1 | 62 | 72.9% | 99.4% |

The spatial method returned 167 of the 229 labelled copies, compared with
8 returned by the diagnostic union of hashes on the same cohort: a 69.4
percentage-point increase in observed recall. Equal-source-weight recall
was 73.1%. The candidate set is larger (168 vs 10), and remains a manual
review queue, not an automatic positive declaration.

The scan completed all 35,953 cross-split pairs (including 471 pairs
involving the three images without descriptors) with no budget hit.
These featureless pairs remain in the metric denominators, as do all 62
missed labelled copies. OpenCV 4.14.0 was used locally on CPU. The
[unrounded measurements](COPYDAYS_GEOMETRY_METRICS.json) record counts,
fixed parameters, search coverage and archive fingerprints.

## Reproduce

Use the same ignored local input paths as the [original Copydays run](COPYDAYS_RESULTS.md):

```sh
python -m pip install -e ".[geometry]"
python experiments/evaluate_copydays_geometry.py --original runs/copydays/original.tar.gz --strong runs/copydays/strong.tar.gz --output runs/copydays/geometry-metrics.json
```

## Interpretation

This is promising for recovering shared regions across strong edits, but
it does not establish precision for wildlife data or prove that 167
images are actual leakage. Other-reference pairs are benchmark negatives
defined by filename correspondence; no manual distinctness review was
performed. Camera-trap frames can share a stationary background while
depicting distinct animals; these may be candidates under spatial
matching. Low texture, strong occlusion and nonplanar deformations
can yield missed copies. Model classification performance is separate.

The full Copydays retrieval/mAP protocol, external distractors, crop/JPEG
blocks and independent ecological validation remain outside scope.
Do not tune this algorithm on these results and subsequently represent
the same cohort as an independent test. A separately specified, labelled
evaluation on new material is the next research priority.
