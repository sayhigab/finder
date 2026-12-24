# CPJUMP1: fixed local TIFF channel feasibility check

24 December 2026 UTC. Source: [CPJUMP1 paper](https://doi.org/10.1038/s41592-024-02241-6),
[pinned authors' repository](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f)
and [Cell Painting Gallery CC0 registry](https://registry.opendata.aws/cellpainting-gallery/).
The source was the prior fixed [single-plate public inventory](CPJUMP1_SITES_RESULTS.md).
Before decoding, we selected the lexicographically first and last
(well ID, site ID) pair from its canonical listing, retaining all eight
documented channels of each site. Only these 16 objects were retrieved,
with an aggregate download limit of 64 MiB. Each file size matched the
prior public listing.

| Observation | Result |
|---|---:|
| Files decoded | 16 |
| Physical wells / observed sites | 2 / 2 |
| File bytes | 42,801,530 |
| Decoded pixel values | 18,662,400 |
| Dimensions per TIFF | 1,080 × 1,080 |
| Single-page unsigned 16-bit grayscale LZW files | 16 |
| Sites with complete channel geometry | 2 |
| Exact byte / decoded pixel duplicate groups | 0 / 0 |

Finder decoded TIFFs with Pillow preserving the original 16-bit grayscale
representation. An independent tifffile 2026.12.12 + imagecodecs 2026.11.11
decoder verified all 16 shapes, compression and bit depth and reproduced the
ordered byte/pixel fingerprint, incorporating every decoded value. There were
no dimension/bit-depth mismatches within either selected site. This is not
evidence of registration or a representative estimate of data quality.
Both wells are in validation; cross-split zero is vacuous. No model,
segmentation, labels, masks or biological interpretation was produced.
No source images, raw object keys, selection map or per-file fingerprints
are included in the repository.

## Repeat

First repeat the pinned inventory experiment in CPJUMP1_SITES_RESULTS.md
to obtain runs/plate-listing and runs/site-canonical. The converter requires
the exact canonical input hashes and stops if the cohort changes.

```sh
python experiments/cpjump1_tiffs.py fetch --listing runs/plate-listing --canonical runs/site-canonical --sample runs/tiff-sample
finder-audit microscopy-tiffs --metadata runs/tiff-sample/manifest.csv --channels runs/site-canonical/channels.csv --image-root runs/tiff-sample/local --output runs/tiff-audit
```

The independent reference is optional: use a separate Python 3.12 environment
with NumPy 2.3.5 and pinned decoder packages, not Finder runtime dependencies.

```sh
python -m pip install "numpy==2.3.5" "tifffile==2026.12.12" "imagecodecs==2026.11.11"
python experiments/cpjump1_tiffs.py verify --listing runs/plate-listing --canonical runs/site-canonical --sample runs/tiff-sample --report runs/tiff-audit/microscopy_tiffs.json
```

Local manifest SHA-256:
be210430f777863ed42b5aa76687225c081b127bb48c146a1e5236a28a78660a.
Selection lock SHA-256:
6e077bc3f9fe42c7945ba92cf702cb1ef87af0a853e923d7aafe58b90d7ec53c.
Ordered file-and-pixel fingerprint:
0a21ea779b41eb2a9b7fb8a2cdc9780e287aa79159979533b87ba0a14ec00530.
Exact report SHA-256:
4c54c4b7f674dfdc764553d79e59715d9ac82f5eeefab6c5dd1d74de7544428b.
