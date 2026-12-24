# CPJUMP1: controlled ONNX numerical compatibility fixture

24 December 2026 UTC. Same licensed public sample as
[TIFF validation](CPJUMP1_TIFFS_RESULTS.md) and
[explicit tensor contract](CPJUMP1_TENSORS_RESULTS.md).
No new cohort or biological model was introduced.

The untrained ONNX graph takes the spatial mean of each of eight
full-range float32 channels and multiplies the eight means by a fixed
8 × 2 weight matrix. It returns two arbitrary fixture logits, converted
by the declared softmax semantics. It was not fitted to any data and
does not identify species, cells or biological conditions.

| Observation | Result |
|---|---:|
| Real TIFF channels | 16 |
| Sites with valid distributions | 2 |
| Output probability values compared | 4 |
| Maximum absolute probability error | 0.000002681946 |
| Predefined numerical tolerance | 0.00001 |
| Configured output classes | 2 |
| Distinct predicted fixture classes | 1 |
| Exact top-score ties | 0 |

The independent reference read the same TIFFs using tifffile 2026.12.12
and imagecodecs 2026.11.11, computed full-range float32 inputs via
float64 division followed by cast, then float64 spatial means, linear
map and softmax. The local ONNX Runtime 1.32.0 output matched all four
values within the fixed tolerance; ONNX 1.24.0 built the graph. The
prior tensor fingerprint also matched. This is a numerical smoke test,
**not accuracy, calibration or biological performance**. Both sites
are validation wells, and the simple fixture predicts only one of its
arbitrary output indices. No individual result or biological label
is published.

## Repeat

Use the prior fixed TIFF sample and full-range contract and install
the microscopy ONNX extra. The fixture is generated locally rather
than storing a binary model in the repository.

```sh
python experiments/cpjump1_onnx.py build --contract full-range.json --output runs/numeric-fixture
finder-audit microscopy-onnx --metadata runs/tiff-sample/manifest.csv --contract full-range.json --image-root runs/tiff-sample/local --onnx-model runs/numeric-fixture/fixture.onnx --model-config runs/numeric-fixture/config.json --trusted-local-model --output runs/onnx-audit
```

For verification, use the independent decoder environment described in
the TIFF experiment, with ONNX 1.24.0 and ONNX Runtime 1.32.0 installed:

```sh
python experiments/cpjump1_onnx.py verify --sample runs/tiff-sample --contract full-range.json --fixture runs/numeric-fixture --report runs/onnx-audit/microscopy_onnx.json
```

Fingerprints reproduce this observed runtime execution (not necessarily
every runtime version or CPU):
- Model: 027d0be5fae95b0d7b4db705038c7e86c8a9db4fa306ea171f114590e0f39064
- Config: d2247f05bdf972cd898bb745d4f97ea90816d93a3e89ae29a40e172a64d9d727
- Ordered input/prediction: e737334284e379ff92a5f42871aa64b41668b712c0ba262b660f5c9637a2341d
- Aggregate JSON: fbe8052887ac6e534c9076cbe2967aac6db46286333f50b923aaca4d35ca3011
