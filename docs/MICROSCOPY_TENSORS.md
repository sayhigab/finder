# Explicit microscopy tensor input contract

[Português brasileiro](MICROSCOPY_TENSORS.pt-BR.md)

Use the [local TIFF manifest](MICROSCOPY_TIFFS.md) after reviewing the
inventory and channel semantics. This command prepares selected sites
as NCHW float32 tensors in memory, without invoking a model or saving
image arrays. The contract must describe the exact input you intend to
prepare; Finder cannot infer a trained model's preprocessing.

Example contract.json for a two-channel 1080 × 1080 site:

```json
{
  "schema_version": 1,
  "layout": "NCHW",
  "dtype": "float32",
  "height": 1080,
  "width": 1080,
  "channels": [
    {"channel_id": "DNA", "bit_depth": 16, "scale": "full_range"},
    {"channel_id": "RNA", "bit_depth": 16, "scale": "raw_counts"}
  ]
}
```

This example demonstrates both supported scales, not a recommended
biological preprocessing recipe. Channel order is exactly the JSON
array order. Each site must have exactly those channel IDs and the
declared height, width and individual bit depth; missing, unexpected,
duplicate or incompatible channels fail instead of being filled or
converted. Dimensions never change. Distinct bit depths per channel
are allowed only when explicitly specified.

- raw_counts casts each unsigned 8/16-bit integer exactly to float32.
- full_range divides by 255 or 65535 according to the declared bit
  depth. It does not use image maxima, minima or dataset statistics.

Use the scale that matches the downstream model's documented contract.
No mean/std fitting, histogram equalization, cropping, resampling,
RGB conversion or registration is performed. Bounds include the TIFF
limits, 64 KiB contract, up to 64 channels and 256 MiB per site tensor.

```sh
finder-audit microscopy-tensors --metadata selected.csv --contract contract.json --image-root local-images --output runs/tensors
finder-audit render-metadata-report --run runs/tensors --output runs/tensors-pt --report-locale pt-BR
```

The report counts prepared sites, wells, channels, tensor values/bytes,
and exact tensor duplicate groups across declared partitions. It includes
hashes of the manifest, contract and ordered input/tensor fingerprints,
not raw paths, channel identities or individual arrays. Equal tensors
do not prove biological identity or independence; zero crossing with one
partition filled is vacuous.

For local trusted integration, the iterator exposes each private
in-memory sample using the same validated contract:

```python
from finder_audit.microscopy_tensors import open_microscopy_tensors

contract, hashes, samples = open_microscopy_tensors(
    "selected.csv", "contract.json", "local-images"
)
for sample in samples:
    tensor = sample.tensor  # shape [1, C, H, W], native float32
    # Pass to your own validated model only if its contract matches.
    print(tensor.shape)
```

Consume the iterator once, keep source files stable, and don't retain
unbounded batches. The fingerprint describes the tensor **at preparation**;
mutating it later is outside the audit. The CLI does not perform inference.
[Fixed real CPJUMP1 input check](../experiments/CPJUMP1_TENSORS_RESULTS.md).

For the explicit trusted local classifier compatibility step, see
[ONNX multichannel check](MICROSCOPY_ONNX.md).
