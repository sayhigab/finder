# ENA24-detection: exploratory box geometry audit

Source: [ENA24-detection (LILA BC)](https://lila.science/datasets/ena24detection),
CDLA permissive. Cite Yousif H, Kays R, Zhihai H, *Dynamic Programming
Selection of Object Proposals for Sequence-Level Animal Species
Classification in the Wild*, IEEE Transactions on Circuits and Systems
for Video Technology, 2019. Only the publisher's public metadata JSON
was accessed, not the 3.6 GB image archive. The provider notes that
human images were removed but their metadata remain.

This is an exploratory interoperability check, not a classifier experiment
or a measurement of annotation accuracy. No geometry was repaired.
The rules are those documented in [the CCT guide](../docs/COCO_CAMTRAP.md).

## Reproduce

From an installed Finder checkout:

```sh
mkdir -p runs/ena24
curl -fL https://storage.googleapis.com/public-datasets-lila/ena24/ena24.json -o runs/ena24/source.json
finder-audit coco-camtrap --metadata runs/ena24/source.json --output runs/ena24/preflight
python experiments/ena24_box_check.py runs/ena24/source.json runs/ena24/preflight/coco_camtrap.json
```

Source SHA-256: `8b426c87c948ab91dda10e5b210fc469db8b0c095a15cc7c03bb4ddceffa3160`.
The independent checker parses decimal coordinates directly, verifies the
source digest and compares aggregate counts against Finder's report.
It is specifically for this fixed ENA24 metadata snapshot, not a general
COCO parser.

| Diagnostic | Observed |
| --- | ---: |
| Image records | 9,676 |
| Annotations / absolute box fields | 11,596 |
| Boxes within declared dimensions | 11,531 |
| Boxes exceeding right boundary | 65 |
| Image records with at least one bounded box | 9,624 |
| Image records with at least one out-of-bounds box | 65 |
| Image records with out-of-bounds boxes and no bounded box | 52 |
| Explicit image-level scope | 0 |
| Records with declared location or sequence ID | 0 |

All 11,596 annotations have unspecified scope. All image records declare
positive integer dimensions; 65 boxes (0.56% of annotations) exceed the
right boundary according to those dimensions. An independently computed
decimal check agrees with the counts. The source describes a detection
dataset, but Finder deliberately does not convert unspecified scope into
an explicit image-level label. Without location or sequence keys it cannot
establish a camera/sequence-disjoint evaluation from this file alone.
Actual dimensions, animal visibility, photo availability, annotation quality,
and rights for specific media remain unverified. Raw metadata and identifiers
are not committed.

[PT-BR guide](../docs/COCO_CAMTRAP.pt-BR.md)


## Reviewed-image import negative check

The later `import-coco-camtrap` command was exercised using this same
metadata snapshot, a complete illustrative all-test split CSV, and one
mapped row pointing to an intentionally nonexistent local file. It
rejected the selection at the missing location/sequence metadata gate
before attempting image decode. The run was marked FAILED and did not
materialize a dataset. This is a negative interoperability check, not
a permission claim or a successful import of an ENA24 image.
