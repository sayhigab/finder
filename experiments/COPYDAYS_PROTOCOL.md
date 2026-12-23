# Independent Copydays strong-copy evaluation

Protocol fixed before decoding any benchmark image or calculating any
fingerprint, 2026-12-23. This tests the existing Finder candidate detector,
not a newly trained model. No Caltech or SWG held-out image is reused.

## Source and cohort

The [INRIA Copydays dataset](https://thoth.inrialpes.fr/~jegou/data.php.html#copydays)
includes original photographs and several modified versions. The original
host returned HTTP 503 via HTTPS; the FAIR/VISSL archive mirror responded
for original and strong archives but not JPEG. Use **only** the two accessible
archives, with no substitutions or post-result exclusions:

- https://dl.fbaipublicfiles.com/vissl/datasets/copydays_original.tar.gz
  (217895397 bytes per HEAD)
- https://dl.fbaipublicfiles.com/vissl/datasets/copydays_strong.tar.gz
  (62884651 bytes per HEAD)

Use all 157 originals and 229 strong variants; the counts must match.
Use the first four filename characters for source correspondence, as in
the [published SSCD evaluator](https://github.com/facebookresearch/sscd-copy-detection/blob/main/sscd/datasets/copydays.py).
Each original prefix must be unique and each strong variant must map to
exactly one original. If these checks, archive sizes, or full decoding
fail, stop rather than narrowing the cohort. Store archive SHA-256 and
version information with the result. Read archive regular files only;
do not follow archive links or extract arbitrary member paths.

Source copyright remains with INRIA. The images and raw identifiers stay
local; only code, input archive fingerprints and aggregated results are
published. This is a small isolated research evaluation, not a release of
the dataset.

## Fixed methods and outcomes

Put all originals in the reference partition and all strong variants in
the query partition. In total evaluate 157 * 229 = 35,953 cross-partition
pairs. The filename correspondence defines 229 labelled positives and
35,724 other-reference pairs. The latter are benchmark negatives, not
independently proven visually distinct.

- Use Finder's current grayscale 64-bit dHash and pHash functions, with the
  existing default Hamming threshold of **6** for each. No tuning.
- Run each actual cross-split index with 100,000 comparison checks and
  100,000 candidate matches. Require search_complete and all samples
  processed. Verify returned pair sets exactly against exhaustive Hamming
  comparison; an incomplete or discrepant run is a failed evaluation.
- Report counts of labelled matching/nonmatching pairs, candidate workload,
  precision/recall with explicit denominators, and fraction of queries with
  their labelled source returned. Because each query has one target, this
  last number equals recall. Also report the intersection and union of
  the two candidate sets, clearly labelled diagnostic combinations rather
  than Finder's production behavior. Secondary ranking does not discard
  primary candidates.
- Report number of distinct reference sources represented by queries and
  equal-source-weight mean recall (several queries may derive from one
  original). Do not treat 229 correlated variants as independent evidence.
- No parameter changes based on these outcomes. No score threshold is used
  to declare a person, frame, or pair a confirmed duplicate.

This is **not** the standard Copydays large-gallery retrieval/mAP protocol:
no Flickr/YFCC distractors, JPEG or crop blocks included, no inferred
general population precision, no ecological dataset labels, no claim of
image classifier accuracy. Strong variants are difficult edited copies
rather than a sample of wildlife burst frames. Any weak recall is a
finding, not cause for changing the threshold on this cohort.
