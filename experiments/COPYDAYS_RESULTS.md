# Copydays strong-copy challenge: results

The fixed [protocol](COPYDAYS_PROTOCOL.md) evaluates Finder's existing
perceptual-hash detector on 157 original and 229 externally generated strong
copies from INRIA Copydays. All 386 images decoded successfully; every strong
copy mapped to exactly one original by the published prefix correspondence.
All 157 source groups were represented. There were 35,953 original-query
pairs, including 229 labelled matches and 35,724 other-reference pairs.

## Findings

**The cross-split index is exact for its chosen Hamming metric, but the
global hashes are inadequate for heavily edited copies.** At the existing
threshold of six bits:

| Candidate rule | All candidates | Labelled matches | Other-reference hits | Missed matches | Benchmark precision | Recall | Equal-source recall |
|---|---:|---:|---:|---:|---:|---:|---:|
| dHash | 9 | 7 | 2 | 222 | 77.8% | 3.1% | 2.1% |
| pHash | 5 | 5 | 0 | 224 | 100% | 2.2% | 1.5% |
| Both (diagnostic) | 4 | 4 | 0 | 225 | 100% | 1.7% | 0.9% |
| Either (diagnostic) | 10 | 8 | 2 | 221 | 80.0% | 3.5% | 2.8% |

All positives and all other-reference pairs were considered. The tiny
candidate set makes the apparent 100% precision uninformative as evidence
of reliability. Neither hash found most transformed positives, and using
both together does not fix the problem. These are counts, not statistical
claims about independent queries. No threshold was adjusted.

The actual indexed detector was run with secondary ranking and sufficient
budgets. Its primary candidate sets for dHash and pHash matched exhaustive
pair comparison exactly. Search completed in both cases (783 and 650
cross-split distinct-hash checks, respectively). This tests the index against
the metric and separates retrieval failures due to the fingerprints
from retrieval failures caused by an incomplete search.

## Reproduce

Download the two archives referenced in the protocol, without extracting
them in the repository. Example filenames below assume a local ignored
`runs/copydays` directory. From the repository root with Finder installed:

```sh
python experiments/evaluate_copydays.py --original runs/copydays/original.tar.gz --strong runs/copydays/strong.tar.gz --output runs/copydays/metrics.json
```

The evaluator verifies the fixed archive sizes and SHA-256 fingerprints,
reads only expected regular JPEG members under generated temporary filenames,
fully decodes each image, then verifies the index against exhaustive search.
The [recorded aggregate metrics](COPYDAYS_METRICS.json) contain dependency
versions, source fingerprints, integer counts and unrounded fractions.
Tested on CPU with Python 3.12.16, NumPy 2.3.5 and Pillow 13.0.0. Images,
EXIF data and source names are not included; copyright remains with INRIA.

## Scope and consequence

This is not the standard full Copydays retrieval/mAP protocol: the crop/JPEG
blocks and external distractors were not included. Other-reference pairs
are negatives by correspondence, not individually confirmed visually
distinct. These strongly transformed vacation photos are not camera-trap
bursts. The metric is not model classification accuracy, and these results
cannot establish population precision or recall on wildlife data.

The practical implication is that a complete Finder scan with no hash
candidates must never be interpreted as absence of heavily modified copies.
A copy-specific representation or local geometric match is a promising
next research question. Any future design informed by this challenge must
treat it as regression evidence rather than independent confirmation and
use a separately fixed evaluation for generalization.

Sources: [INRIA dataset and copyright notice](https://thoth.inrialpes.fr/~jegou/data.php.html#copydays);
[SSCD evaluator filename correspondence](https://github.com/facebookresearch/sscd-copy-detection/blob/main/sscd/datasets/copydays.py).
