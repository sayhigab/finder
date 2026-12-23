# SWG CCT import compatibility results

This is a real-media interoperability check on the fixed small subset of
the **existing** SWG cohort, not a new model benchmark. See the
[protocol](SWG_IMPORT_PROTOCOL.md), [original study](SWG_RESULTS.md) and
[LILA source](https://lila.science/datasets/swg-camera-traps).
No classifier was run. The pinned source data and non-public working
files remain local.

| Stage | Count |
|---|---:|
| Fixed selection | 12 (6 train, 6 test; 6 location groups) |
| Successfully downloaded | 12 |
| Single-frame JPEG | 4 |
| Unsupported multi-picture JPEG (MPO) | 8 |
| JPEG remaining after private provisional visual review | 2 |
| JPEG rejected as visually ambiguous | 2 |
| Successfully imported | 2 (1 train, 1 test; 2 location groups) |
| Selected sequences | 2 |
| Imported bytes | 2,690,579 |
| Selected location / sequence overlap across splits | 0 / 0 |
| Exact byte duplicates | 0 |

The 75,988,493-byte source JSON exceeded the 64 MiB limit; compact
serialization of the entire parsed object reduced it to 59,962,621
bytes without dropping fields or records (round-trip object equality
verified). Archive, original JSON, compact JSON and selection hashes
are in the [protocol](SWG_IMPORT_PROTOCOL.md). The full metadata
preflight counts 120,321 image records, 133,837 annotation records,
101,659 absolute boxes and 50,389 declared sequences.
An illustrative source split assigned all 120,321 records without
location, sequence or exact reference overlap.

The four format-compatible images were privately reviewed with
full-frame thumbnails and enlarged annotated regions. Two wild-pig
images had visible animal evidence in the declared box and no visible
people; two dark small-mammal images were too ambiguous to keep.
These are provisional AI-assisted visual judgments, not independent
species identification. Both retained photographs had one box and
explicit image-level source scope. No missing location, sequence or
annotation was invented. The two imported photos have a single shared
category, so **no claim of classifier readiness** is warranted.
The selected format and visibility attrition are recorded, not hidden
through replacement. Eight MPO files were not imported or transcoded.

An independent rational arithmetic check agreed with the output manifest
pixel edges, category, split, group and sequence mapping and original
image bytes. The ordinary Finder scan completed on both photos without
cross-split exact pixel overlap or near-duplicate candidates. This tiny
sample cannot establish independence or detection accuracy. A separate
negative run with a visually reviewed unsupported MPO raised the expected
format error and produced no partial dataset; `run.json` recorded FAILED.
No source photos, filenames, source coordinates, raw IDs, private review
records or thumbnails are distributed.

## Reproduce locally

Download the pinned archive by following the publisher's link in the
[protocol](SWG_IMPORT_PROTOCOL.md). Install Finder and run:

```sh
mkdir -p runs/swg-import
python experiments/swg_import_check.py prepare --archive runs/swg-import/metadata.zip --output runs/swg-import
python experiments/swg_import_check.py download --output runs/swg-import
```

The fixed selection hash must match the protocol. The second command
produces a private contact sheet including the unsupported primary frames
for possible rejection testing. Inspect each supported frame and its
annotation (zoom/crop locally when needed); confirm use permission, and
write your own private review map according to the
[CCT import guide](../docs/COCO_CAMTRAP.md). No row is deemed reviewed by the
script. Ambiguous images must stay out; differences in review should be
reported, not interpreted as changes in decoder performance.

```sh
finder-audit import-coco-camtrap --metadata runs/swg-import/metadata.json --split-plan runs/swg-import/splits.csv --image-map runs/swg-import/reviewed.csv --image-root runs/swg-import/local --reviewed-local-images --output runs/swg-import/import
python experiments/swg_import_check.py verify --output runs/swg-import --run runs/swg-import/import
finder-audit scan --manifest runs/swg-import/import/dataset/manifest.csv --output runs/swg-import/scan
```

The high observed MPO fraction is a concrete compatibility limitation.
A later explicit, verified-primary-frame option may be worth evaluating;
do not silently widen default format acceptance or treat multi-picture
files as ordinary single-frame images.
