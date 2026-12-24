# CPJUMP1: explicit multichannel input contract feasibility check

24 December 2026 UTC. Source: [CPJUMP1 paper](https://doi.org/10.1038/s41592-024-02241-6),
[pinned authors' repository](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f)
and [Cell Painting Gallery CC0 registry](https://registry.opendata.aws/cellpainting-gallery/).
This repeats the **same fixed sample**, not a new cohort:
[TIFF feasibility check](CPJUMP1_TIFFS_RESULTS.md). The 16 public TIFFs
were reacquired after a local environment reset, and the original ordered
file/pixel fingerprint and exact TIFF aggregate JSON reproduced.

Two explicit contracts were tested: eight 16-bit channels ordered 1–8,
shape [1,8,1080,1080], float32, with either all channels raw_counts or
all channels full_range (divide by 65535). These are mathematical
compatibility checks, **not** recommended model normalization.

| Observation | Result for each contract |
|---|---:|
| Physical wells / site tensors | 2 / 2 |
| TIFF channels read | 16 |
| Tensor values | 18,662,400 |
| Total tensor bytes | 74,649,600 |
| Exact integer round-trip | All 18,662,400 values |

The independent tifffile 2026.12.12 + imagecodecs 2026.11.11 reference
decoded every original pixel and used float64 division followed by
float32 cast, distinct from Finder's float32 scaling path. The ordered
tensor/input fingerprint matched for both contracts; the raw and scaled
fingerprints differ as expected. On the original values, 18,658,201 of
18,662,400 (99.9775%) exceed 255: a naive direct saturation of raw counts
to the 8-bit range would clip those values. This does not imply all
properly rescaled 8-bit representations behave that way. The full-range
contract allowed recovery by rounding after multiplication by 65535.
The unit tests also verify all 65,536 possible uint16 values round-trip,
explicit channel order independent of manifest row order, and fail-closed
missing or incompatible channels.

Both sites are validation wells. Zero cross-partition exact tensor
duplicates is vacuous, no inference was run and no biological
generalization or model accuracy was measured. Equal shapes do not
establish optical registration. No tensors or images are distributed.

## Repeat

Repeat the fixed TIFF experiment to obtain runs/tiff-sample. Then:

```sh
python experiments/cpjump1_tensors.py contract --scale full_range --output full-range.json
finder-audit microscopy-tensors --metadata runs/tiff-sample/manifest.csv --contract full-range.json --image-root runs/tiff-sample/local --output runs/full-range
python experiments/cpjump1_tensors.py contract --scale raw_counts --output raw-counts.json
finder-audit microscopy-tensors --metadata runs/tiff-sample/manifest.csv --contract raw-counts.json --image-root runs/tiff-sample/local --output runs/raw-counts
```

Use the independent environment from the TIFF experiment (NumPy 2.3.5,
tifffile 2026.12.12, imagecodecs 2026.11.11):

```sh
python experiments/cpjump1_tensors.py verify --sample runs/tiff-sample --contract full-range.json --report runs/full-range/microscopy_tensors.json
python experiments/cpjump1_tensors.py verify --sample runs/tiff-sample --contract raw-counts.json --report runs/raw-counts/microscopy_tensors.json
```

Manifest SHA-256: be210430f777863ed42b5aa76687225c081b127bb48c146a1e5236a28a78660a.

| SHA-256 | full_range | raw_counts |
|---|---|---|
| Contract | 8ccaa3dfb70d648dc1f202647119fb81e6f46936b0209df46eca2ebcc38a2d23 | 342d0129b5650eddb64b01df9de099ec3c1ae8e0fb7fda63303dace13e982b7b |
| Ordered input/tensor fingerprint | f2a3b09165cc89c9fb35fbd0d69cb2d4a40f257226b9c1a459816c8f0d9f1826 | a8dbd0645c1b51288ca87ffb5dd8d8aceb00c8d8c0de6a85c6af082192b3cc66 |
| Aggregate JSON | 55ef66b60d4efe349748304cfdf6804e9e41b4c9cc9beca80668c97ad7f44d55 | 09bd5c9ad8236350f6e47925ccbd18be82467ee839d7dbf99f6e411d015bc903 |
