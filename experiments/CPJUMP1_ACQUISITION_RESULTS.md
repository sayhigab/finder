# CPJUMP1: recorded acquisition order, not inferred file-name order

The earlier [trained classifier pilot](CPJUMP1_CELLLINE_RESULTS.md) identified
a possible acquisition-order confound from the public directory listing.
We now verify the order against the instrument's explicit Harmony V5
`MeasurementStartTime` metadata, not the acquisition directory name.

## Method

Use the pinned source metadata and hashes from
[CPJUMP1_WELLS_RESULTS.md](CPJUMP1_WELLS_RESULTS.md). Select all four plates
per cell-line label (A549, U2OS) in each of two fixed contexts: Compound
24 hours (the earlier pilot) and CRISPR 96 hours (additional metadata-only
cohort). All 16 plates share the known author batch 2020_11_04_CPJUMP1.
Each context is a declared comparison group, not a claim of physically
continuous acquisition or randomized conditions. The original pilot's
first-two/last-two lexically sorted plate rule per class is applied to each
context; the CRISPR split is illustrative, not the authors' split.
No perturbation targets or doses are used.

For each plate, confirm a unique primary acquisition directory through
public object listings and request only bytes 0–65,535 of the public
`Images/Index.idx.xml`. Require HTTP 206 and the exact range, verify
the embedded plate ID and unique measurement ID and read a unique
`MeasurementStartTime` with offset. Compare exact UTC seconds (including
fractional seconds) within the corresponding context; assign integer ranks,
reject tied timestamps. The 16 bounded metadata prefixes total 1,048,576
bytes. No TIFF or other image object was accessed. No individual IDs,
ordered times or private metadata-prefix copies are published.

## Result

| Scope | Declared groups | Label pairs within group | Disjoint pairs | Consecutive selected pairs | Transitions |
|---|---:|---:|---:|---:|---:|
| All | 2 | 2 | 2 | 14 | 2 |
| Train | 2 | 2 | 2 | 6 | 2 |
| Validation | 0 | 0 | 0 | 0 | 0 |
| Test | 2 | 2 | 2 | 6 | 2 |

Both contexts have completely separated label order spans, including
within the illustrative train and test partitions. The two groups cross
partitions, but **zero physical plates** do. There are eight acquisitions
in each partition, 16 distinct physical plates, no repeats and no labels
absent from training. A direct exhaustive comparison of the original
offset-aware timestamps across each label pair independently agreed with
all reported separation and transition counts. This supports the prior
warning with instrument-recorded metadata, and shows the same structure
in another context. The test does not establish that acquisition order
caused classifier predictions, that all CPJUMP1 images have this structure,
or that the author-defined split is invalid. No model ran in this check;
the CRISPR context has no measured accuracy.

## Reproduce

Prepare `runs/acquisition/source` with the three pinned files described
in [the well study](CPJUMP1_WELLS_RESULTS.md). The following script reads
public metadata prefixes only, and stores them locally in a fresh
directory.

```sh
python experiments/cpjump1_acquisition.py --directory runs/acquisition
finder-audit microscopy-acquisition --metadata runs/acquisition/acquisitions.csv --output runs/acquisition/audit --report-locale pt-BR
finder-audit render-metadata-report --run runs/acquisition/audit --output runs/acquisition/report-en --report-locale en
python experiments/cpjump1_acquisition.py --directory runs/acquisition --report runs/acquisition/audit/microscopy_acquisition.json
```

Compare aggregate JSON `order_diagnostics` to the independently computed
`reference.json`. Fingerprints for the recorded execution:

| Artifact | SHA-256 |
|---|---|
| Sorted header-hash digest | `1d09c94b5bc313f85979f9cc4479de7f319c79286c8770870dbf249934ef5ea8` |
| Normalized acquisition CSV | `ebef44d8f237cceac9789f695b28d1655a5b85e4127a3da098997a403e04c167` |
| Reference aggregate | `309d94456ef5847a35aab3d5759cb622f3bc1fda007d5a61e3c215bfb712afcc` |
| Finder audit JSON | `e6d3689a346b086501dbe0f7bcec9035da871f510a75bcb94b50bfcbdb60611d` |

Sources: [CPJUMP1 paper](https://doi.org/10.1038/s41592-024-02241-6),
[pinned data documentation](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f),
[Cell Painting Gallery CC0](https://registry.opendata.aws/cellpainting-gallery/).
