# Local TIFF channel preflight

[Português brasileiro](MICROSCOPY_TIFFS.pt-BR.md)

After the [file inventory preflight](MICROSCOPY_SITES.md), select local TIFF
files for pixel-level inspection. Prepare this manifest explicitly, with
the seven columns in this order:

```csv
acquisition_id,plate_id,well_id,site_id,channel_id,split,image
A1,P1,A01,1,DNA,site-a-dna.tif
A1,P1,A01,1,RNA,site-a-rna.tif
```

Use the same expected channel contract (channel_id CSV) as the inventory.
This checks only selected local files, not the entire source inventory.
Each physical well must have one split. Do not map two slots to the same
path or physical file. Paths must be portable, relative to a trusted
image root, and may not traverse symlinks.

```sh
finder-audit microscopy-tiffs --metadata selected.csv --channels channels.csv --image-root local-images --output runs/tiff-audit
finder-audit render-metadata-report --run runs/tiff-audit --output runs/tiff-audit-pt --report-locale pt-BR
```

Supported: single-page unsigned 8-bit or 16-bit MINISBLACK grayscale TIFF,
one sample per pixel, normal orientation, no extra samples. Pillow must
decode the original bit depth and 2D shape. No RGB conversion, intensity
normalization, stacking, resizing, registration or segmentation takes place.
Unsupported formats and detected decoding errors fail the run. Bounds: 4,096 files, 64 MiB per file,
2 GiB total file bytes, 40 million pixels per file and 500 million total
decoded pixels. CSVs retain the inventory CSV bounds.

The aggregate report includes shape/depth histogram, missing or unexpected
channels, dimensions and bit-depth mismatches within observed sites, and
exact byte/pixel duplicate groups across splits. Complete geometry means
exactly the expected channels with equal dimensions and bit depth; it does
not establish optical registration or independence. Exact pixel digests
include dimensions and bit depth, using canonical little-endian unsigned
pixel bytes in row order. They are not perceptual scores. Re-encoded
equivalent files may share a pixel digest but not a byte digest.

JSON and run provenance include aggregate counts and the fingerprint of
the ordered list of byte/pixel digests, not raw identifiers or individual
file hashes. Reports can be rendered again without the TIFFs. No images
are copied, rewritten or exported, and no model is run.

[Real CPJUMP1 TIFF result](../experiments/CPJUMP1_TIFFS_RESULTS.md).

To explicitly prepare a multichannel float32 input without losing the original
unsigned precision, see [tensor input contract](MICROSCOPY_TENSORS.md).
