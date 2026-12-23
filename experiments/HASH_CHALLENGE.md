# Perceptual-hash challenge (2026-12-23 UTC)

Informed by [imagededup's PHash](https://github.com/idealo/imagededup/blob/f0534a6ec10c02379c627696fbd486841068631c/imagededup/methods/hashing.py),
Finder implements normalized low-frequency DCT hashing independently in NumPy.
We keep the original dHash default and use an optional second distance to
prioritize review. The signals are not bit-exact imagededup outputs.

## Method and measured results

Thirty images were sampled deterministically (seed 42, five per camera) from
the earlier 120-image pilot. Four known transformations produced 120 positive
pairs. We fixed Hamming distance ≤6 for both methods; the threshold was not
tuned on the results. The negative challenge is the 17 previously manually
reviewed visually distinct cross-camera candidates from the locked study.
They were *selected by dHash*, so this is a deliberately difficult biased set,
not a representative sample of negative pairs. Ten reviewed same-camera pairs
are treated as uncertain, not ground-truth negatives.

| Positive transformation | Pairs | dHash hits | pHash hits | Both hits |
|---|---:|---:|---:|---:|
| Resize to half dimensions | 30 | 30 | 30 | 30 |
| JPEG quality 40 | 30 | 30 | 30 | 30 |
| Brightness 80% | 30 | 30 | 30 | 30 |
| Crop 5% from each edge | 30 | 23 | 0 | 0 |
| All | 120 | 113 | 90 | 90 |

On the 17 reviewed cross-camera challenge pairs, dHash flagged 17 and pHash
flagged zero; all 17 are visually distinct, but this does **not** measure a
population false-positive rate or precision. For ten same-camera uncertain
pairs, dHash flagged ten and pHash flagged four.

In the 400-image locked cohort, dHash generated 2,282 candidate pairs and
pHash 162; 138 were shared and the union was 2,306. The dual-ranking scan
retained all 2,282 dHash pairs, placing the 138 agreement pairs ahead of the
others. This makes a bounded first review more manageable without claiming
these 138 are confirmed duplicates or excluding the other 2,144.

The human-review summary retained the previously reviewed selections: 17
distinct, ten uncertain, 2,255 unreviewed, zero confirmed duplicates.

## Decision

Do not filter by both hashes: it would miss 23 positive cropped variants
that dHash detects in this challenge. pHash can independently discover some
additional pairs, but neither signal reliably identifies duplicates across
all transformations. Next evaluation should use independently annotated
negatives, representative sampling, independent positive transformations,
and explicit threshold validation. No causal leakage or population precision
claim follows from this exploratory challenge.

## Reproduce

With the local datasets and pre-prediction review from the previous experiments:

```bash
python experiments/hash_challenge.py --pilot runs/caltech-pilot/dataset/manifest.csv --locked runs/locked-data/manifest.csv --review runs/locked-review/review.json --output runs/hash-challenge/aggregate.json
```

The [aggregate JSON](HASH_CHALLENGE_METRICS.json) contains counts only. No source
images, sample IDs, model weights or private review notes are published.
