# Wellington footer exclusion regression: results

After the [independent Wellington study](WELLINGTON_GEOMETRY_RESULTS.md)
showed that generic camera-generated footers can dominate spatial matches,
Finder gained a user-declared exclusion rectangle. The
[paired regression protocol](WELLINGTON_FOOTER_PROTOCOL.md) compares full
image matching against the same geometry mode with the bottom 10% of
each raw image excluded. This is **regression on the earlier cohort, not
independent confirmation** or a justification to enable this mask by default.

The exact 48 previous originals were re-materialized and verified by the
same ordered source-byte digest. Each had one half-size JPEG quality 25
query, so its footer position was preserved. Both scans completed all
2,304 cross-partition pairs and no geometry setting was retuned.

| Pair stratum | Total pairs | Full image candidates | With exclusion | Retained | Removed | Added |
|---|---:|---:|---:|---:|---:|---:|
| Known copied source | 48 | 48 | 47 | 47 | 1 | 0 |
| Other source, same location key | 144 | 70 | 30 | 30 | 40 | 0 |
| Other source, different location keys | 2112 | 495 | 0 | 0 | 495 | 0 |
| **All** | **2304** | **613** | **77** | **77** | **536** | **0** |

The explicit mask reduced total review candidates by 87.4%, retained
47/48 known copies (97.9%) and removed all 495 prior cross-location
other-source candidates in this narrow challenge. The other-source pairs
are not all confirmed false positives. Shared backgrounds still generate
30 other-source candidates within location keys.

The mask has a measurable cost: one valid copy was missed, two images
had no usable descriptors after the mask, and 95 pairs involving them
were counted as featureless but still included in the denominators.
1,384 near-boundary keypoints were rejected across 96 images. The actual
masked area was exactly 10% for all resized images and the full-image
exact-pixel cross-partition check was zero. The input bytes remained
unchanged. OpenCV 4.14.0 was used for both runs.

## Reproduce

```sh
python -m pip install -e ".[geometry]"
python experiments/wellington_footer_regression.py --metadata runs/wellington/metadata.zip --work runs/wellington-footer/private --output runs/wellington-footer/metrics.json
```

The [aggregate result](WELLINGTON_FOOTER_METRICS.json) includes paired
counts, masks, complete-search diagnostics, exact-pixel overlap and
source hashes. The earlier metadata archive is pinned in the source
selection. No image or raw location identifiers are published.

The new [CLI option](../docs/GEOMETRY.md#explicitly-exclude-known-camera-overlays)
applies only when chosen by the user. A shared fixed rectangle should not
be used on rotated/cropped images or mixed overlay layouts without
reviewing them first. This evaluation deliberately uses only one type
of copy that preserves footer layout. The same cohort informed the mask,
so a separately specified independent camera-trap evaluation is required
before claiming generalization. Do not use this result to hide evidence,
automatically remove files, or establish absent leakage.
