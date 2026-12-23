# Snapshot Karoo: declared annotation scope and category coverage

Source: [Snapshot Karoo season 1](https://lila.science/datasets/snapshot-karoo),
Snapshot Safari, CDLA-Permissive. The catalog reports 38,074 available
images and 14,889 sequences; the pinned metadata contains 38,293 image
records and 38,320 annotation rows for 14,889 sequences and 15 locations.
The publisher states that human-containing images were removed while
their labels remain. We did not resolve any file references or check
individual image availability. The publisher also explicitly warns
that annotations linked to individual images are reliable at the
sequence level, not necessarily at the frame level.

All 38,320 annotation rows declare sequence-level scope; **zero rows
declare image-level or unspecified scope**. This is why Finder does not
treat these records as independently labeled frames. The
[predeclared protocol](KAROO_SEQUENCE_PROTOCOL.md) counts distinct
(category, unit) pairs without propagating labels.

| Declared support across 38 categories | Image records | Sequences | Locations |
|---|---:|---:|---:|
| Distinct category/unit pairs | 38,320 | 14,900 | 221 |
| Median units per category | 13.5 | 8 | 4 |
| Categories with only one known unit | 4 | 8 | 9 |

These are annotated supports, not independent sample sizes or confirmed
species appearances. Counting image/category pairs instead of
sequence/category pairs would inflate support by a factor of 2.57 in
this source. 11,703 sequences have explicit sequence labels attached
to multiple records. None of those sequences have differing declared
sequence-level category sets among their labeled records. This does
not confirm labels visually.

## Illustrative split coverage

Both fixed assignments kept the declared sequences intact. The
location grouping removed location overlap, but class coverage may
become much less uniform. Report category presence by declared
annotation scope, comparing with train in the same scope.

| Key | Train / validation / test records | Crossing locations | Declared categories train / validation / test | Validation / test categories absent from training |
|---|---:|---:|---:|---:|
| Sequence | 23,007 / 7,629 / 7,657 | 15 | 34 / 26 / 25 | 2 / 2 |
| Location | 14,452 / 10,110 / 13,731 | 0 | 35 / 28 / 17 | 3 / 0 |

No plan was adjusted. Zero unseen category IDs in the location test
does not validate a closed-set model or make the test representative
of all 38 declared categories. All coverage is sequence scope; there
are no explicit image-scope category records to measure. The assignments
are artificial, not provided by the publisher. No model was evaluated.

## Exploratory frame-index convention check

The standard [CCT documentation](https://lila.science/coco-camera-traps)
defines frame indices starting at zero. The original strict check
flagged all 14,889 Karoo sequences as containing an out-of-range ordinal
under that convention. We investigated the apparent mismatch, adding a
separate diagnostic without modifying source rows or relaxing the
zero-based flag. Every one of the 14,889 sequences has complete unique
one-based indices (1 through its declared frame count). Thus the strict
flags here reflect a consistent source convention, not demonstrated
corruption. The new diagnostic also identifies complete zero-based and
neither-convention groups and leaves incomplete sequences unclassified.
No setting is inferred and no data changed.

## Reproduce

Download the season 1 metadata ZIP linked by the publisher, then run:

```sh
python experiments/karoo_sequence.py --archive runs/karoo/source.zip --work runs/karoo/reproduction-private --output runs/karoo/metrics.json
```

An independent distinct-pair calculation matched Finder across all
four scopes, the full source, and both assignments' three splits.
The [aggregate metrics](KAROO_SEQUENCE_METRICS.json) include the final
exploratory ordinal diagnostic. The work directory contains original
metadata and image assignment CSVs; keep these private. No raw
category names, identifiers, file references or media were published.
