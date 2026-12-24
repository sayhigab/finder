# CPJUMP1: microscopy metadata interoperability

This is Finder's first microscopy-domain metadata audit, not a
model or image benchmark. It uses the authors' representation-learning
example split in [Chandrasekaran et al., Nature Methods (2024)](https://doi.org/10.1038/s41592-024-02241-6)
and their [pinned CPJUMP1 repository](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f).
The authors license data, results and figures as CC0 1.0; the code is
BSD-3-Clause. See also [Cell Painting Gallery data license](https://registry.opendata.aws/cellpainting-gallery/).
This check uses metadata only; no original table, raw identifiers,
sequences, concentrations, images or cell masks are redistributed.

## Conversion

The published [example split](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/blob/56845c7d4dc322652952783d91dae0ffef47829f/datasplits/README.md)
assigns genetic modalities to train and chemical modality at separate
timepoints to validation/test. The split rows are contexts, not image
or well records. Join exactly by sample ID, cell line, timepoint and
modality, additionally checking target string and timepoint-code
agreement, then map `validate` to Finder's `validation`. No assignment
is optimized or changed. All 3,276 context rows match 15,275 distinct
plate/well rows, and all well rows match. Every row agrees with its
declared assay plate barcode. The author paper describes reimaging
of some plates under additional conditions; therefore, if its broader
experiment table lists multiple batch strings for a plate, mark that
plate's well records batch-ambiguous rather than choosing a batch.
A single listed batch is declared support, not verified imaging identity.

| Diagnostic | Result |
|---|---:|
| Well records | 15,275 |
| Physical plate barcodes | 40 |
| Matched context rows | 3,276 |
| Cell lines / modalities | 2 / 3 |
| Perturbation IDs scoped by modality | 819 |
| Nonempty declared target strings | 178 |
| Wells without declared target | 1,010 |
| Plates with multiple linked batch strings | 16 |
| Wells with ambiguous batch binding | 6,144 |
| Wells with single linked batch string | 9,131 |
| Known batch identities among the single-linked subset | 1 |

The two perturbation counts differ by one if sample IDs are counted
without modality; Finder deliberately scopes by modality. Target
strings are not independently verified biological labels.

| Declared source split | Wells | Plates | Ambiguous-batch wells |
|---|---:|---:|---:|
| Train | 9,215 | 24 | 4,608 |
| Validation | 2,988 | 8 | 0 |
| Test | 3,072 | 8 | 1,536 |

## Overlap is conditional on the scientific question

No physical plate or full perturbation context crosses the published
split. The one known batch appears across all three partitions, covering
9,131 wells; we cannot establish batch independence for the 6,144
ambiguous wells. The 307 validation/test perturbation identities recur
at the distinct timepoints, intentionally according to the source
split; none of these modality-scoped chemical identities are in train.
The 160 nonempty declared targets in validation/test also appear
in train, consistent with the cross-modal representation question.
These facts **do not invalidate the authors' split**. A different
scientific question about generalization to a new imaging batch or
target would need a different predefined evaluation plan.

An independent SQLite join and grouping on the original tables agreed
with all 15,275 well records and overlap counts (including pairwise
counts and affected rows) across seven identity namespaces. No cells,
fields of view, image bytes, model scores or medical interpretation
were inferred. No object boxes exist in this well table; a later image
experiment must establish a separate channel/field-of-view contract and
real annotation evidence, not invent rectangular masks or treat wells
as images.

## Reproduce locally

Use the pinned official commit above to obtain these three files,
keeping the tables local:

| Path | SHA-256 |
|---|---|
| `datasplits/cpjump1_metadata.csv` | `69bfe6d5c29bd9a10d49f81b2dc117900da2b7999df5640c379332c0545b251e` |
| `benchmark/output/experiment-metadata.tsv` | `86d845dc152cbc3569072160e5881d550364dd9caf0336e5daa6adc5b63b1852` |
| `datasplits/representation_learning_split_example_1.csv` | `9c1903ec80c3274848ac4ddac7d16e009dd8829f5a332aedd9037e1e7751dc80` |

Place the files under `runs/cpjump1/source/` using their basenames.
Install Finder and run:

```sh
python experiments/cpjump1_wells.py prepare --source runs/cpjump1/source --output runs/cpjump1/wells-private.csv
finder-audit microscopy-wells --metadata runs/cpjump1/wells-private.csv --output runs/cpjump1/preflight --report-locale pt-BR
python experiments/cpjump1_wells.py verify --source runs/cpjump1/source --report runs/cpjump1/preflight/microscopy_wells.json
```

The normalized private table is SHA-256
`6b3e1e6e1296776bb812fff01d61fee90694d280bc4e5a96f549ff07f803280d`
using the pinned files and CSV writer. This is an audit of declared
metadata, not an official CPJUMP1 benchmark result.
