# CPJUMP1: declared well plan versus public file inventory

Metadata-only interoperability check, 24 December 2026 UTC.
Source: [CPJUMP1 paper](https://doi.org/10.1038/s41592-024-02241-6),
[pinned authors' repository](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f),
and [Cell Painting Gallery CC0 registry](https://registry.opendata.aws/cellpainting-gallery/).
The authors document the public S3 prefix, the row/column/site/channel filename
convention and eight channels per site. No images, plate layout contents,
biological labels or coordinates were retrieved in this check.

We fixed one public acquisition in the primary batch, whose original
experiment-metadata table lists 27,640 images (one fewer than 384 × 9 × 8).
The prior pinned [well conversion](CPJUMP1_WELLS_RESULTS.md) assigns its
384 wells to validation. The S3 delimiter listing returned one matching
acquisition folder. We listed its Images prefix with unsigned ListObjectsV2,
at most 40 pages of 1,000 keys, and checked the pagination chain. There were
28 pages, 27,648 TIFF file references and a separate Index.idx.xml reference.
No object contents were requested.

| Observation | Count |
|---|---:|
| Declared wells | 384 |
| Wells with inventory | 384 |
| Distinct acquisition/well/site keys | 3,456 |
| TIFF references | 27,648 |
| Expected channels | 8 |
| Complete observed sites | 3,456 |
| Missing expected channel slots | 0 |
| Unexpected channels or repeated channel slots | 0 |
| Reused exact references | 0 |

Independent SQLite grouping of fixed-width key components confirmed all
384 wells have nine observed sites; each of the eight channels has 3,456
references. Each observed site has eight distinct channel IDs and eight
file rows. The listing is **eight references larger than the historical
metadata count**; we cannot determine why from this check. This is not
proof that the authors' count was wrong at the time, or that the files
are readable. All wells are validation: zero cross-split reference overlap
is vacuous. No classifier was run.

## Repeat

Follow the pinned conversion in CPJUMP1_WELLS_RESULTS.md, saving its output
as `runs/cpjump1/wells-private.csv`. Use a new directory for each attempt.
The public listing may change over time.

```sh
python experiments/cpjump1_sites.py list --listing runs/plate-listing
python experiments/cpjump1_sites.py prepare --listing runs/plate-listing --wells runs/cpjump1/wells-private.csv --output runs/site-canonical
finder-audit microscopy-sites --metadata runs/site-canonical/wells.csv --inventory runs/site-canonical/inventory.csv --channels runs/site-canonical/channels.csv --output runs/site-audit
python experiments/cpjump1_sites.py verify --listing runs/plate-listing --wells runs/cpjump1/wells-private.csv --output runs/site-reference --report runs/site-audit/microscopy_sites.json
```

Keep listing pages and canonical CSVs local. The observed sorted key/size
listing SHA-256 (compact UTF-8 JSON) was
`f903cea7afc07186cd0db95e4c50f3639db8fee8739012c187c7280dc95fabe0`.
Canonical SHA-256:
- wells.csv: `5efbd6f4b5ff1501cecb5d47d13bbda1b8aeb09ed1d7c4cd188039cc31e64a8f`
- inventory.csv: `687d1e6f0a5a88801e19d6c07061019be9067fb5a38fe7cef4daadcbbffacef2`
- channels.csv: `d4f3a9f86da9eb40f1409bda3e96d0cca17cbf49e3faa2ad4c48b878050debfd`
- JSON report: `f1b39b79f86a27b3867d1f3ec12a41f187767a7b2a6a0d932a2a9de34825ce42`

This fixed, single-plate inventory is a feasibility check, not a representative
estimate of CPJUMP1 coverage or an independent model benchmark.
