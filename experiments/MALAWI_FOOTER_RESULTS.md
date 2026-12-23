# Independent Nkhotakota footer exclusion: results

The rectangle developed from Wellington was tested **unchanged** on an
independently selected cohort of real wildlife images from Nkhotakota
Wildlife Reserve, Malawi. See the [fixed protocol](MALAWI_FOOTER_PROTOCOL.md)
and [dataset description](https://lila.science/datasets/nkhotakota-camera-traps/).
The sample comprises 48 originals (24 yellow baboon, 24 cape bushbuck
image labels) from 12 metadata location keys, four distinct dates per
key. This is not the dataset's official evaluation split. The pre-score
layout review found bottom camera overlays in all 48.

Each original was paired with one half-size JPEG quality 25 copy.
Both scans processed every one of the 2,304 cross-partition pairs using
the same geometry thresholds; only the explicit bottom-decile mask
differed.

| Pair stratum | Total pairs | Full image | Bottom 10% excluded | Retained | Removed | Added |
|---|---:|---:|---:|---:|---:|---:|
| Known copied source | 48 | 48 | 47 | 47 | 1 | 0 |
| Other source, same location key | 144 | 99 | 6 | 6 | 93 | 0 |
| Other source, different location keys | 2112 | 1357 | 0 | 0 | 1357 | 0 |
| **All** | **2304** | **1504** | **53** | **53** | **1451** | **0** |

The total review queue shrank by **96.5%**, and 47/48 known copies
(97.9%) remained. All 1,357 cross-location other-source candidates
disappeared. The result replicates the direction and missed-copy cost
observed in Wellington on a separately selected dataset. It does not
establish that each removed pair was a false positive. One known copy
was lost; six same-location other-source candidates remained, and shared
scene backgrounds can still mislead the detector. This supports the
option to explicitly mask known overlays and compare with the unmasked
scan, not a default exclusion or automatic deletion policy.

Both scans had zero featureless pairs. The region occupied exactly 10%
of all resized rasters, and 2,784 near-boundary keypoints were excluded.
There were no exact decoded-pixel duplicates among originals or shared
pixel hashes across partitions. All originals were MPO containers with
a declared primary raster; the primary matched source metadata, and
subsequent thumbnail integrity is not guaranteed. The original bytes
were unchanged and no images or source identifiers are published.

## Reproduce

```sh
python -m pip install -e ".[geometry]"
python experiments/malawi_footer.py --metadata runs/malawi/metadata.zip --work runs/malawi/private
python experiments/malawi_footer.py --metadata runs/malawi/metadata.zip --work runs/malawi/private --output runs/malawi/metrics.json
```

Download the archive from the dataset host linked in the protocol
before running. The first command after installation prepares the
fixed cohort and contact sheet for local review; the second compares
the scans. The [aggregate metrics](MALAWI_FOOTER_METRICS.json) pin source
bytes, config, versions and paired counts.

## Scope

The matched source copies are artificially transformed, not real-world
annotated duplicates. Metadata location keys need not be unique camera
devices, and distinct dates do not prove independence. Only two animal
classes, one simple transformation, a single reserve and a bottom
overlay layout were represented. No results for rotated, cropped or
mixed-layout images follow from this experiment. Other-source pairs
were not individually adjudicated, so population precision cannot be
estimated. A fixed mask can remove genuine content; no thresholds or
defaults have been optimized using this result.
