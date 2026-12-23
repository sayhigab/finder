# Independent Wellington wildlife-copy challenge: results

The fixed [protocol](WELLINGTON_GEOMETRY_PROTOCOL.md) selected 48 previously
unused Wellington camera-trap source images from 12 metadata location
keys and 48 distinct three-frame sequences (24 cat-labelled sequences,
24 hedgehog-labelled sequences). Exactly one frame per sequence was used;
the sequence label does not prove the animal is visible in that frame.
All selected JPEGs matched their metadata dimensions and decoded
successfully. No source substitutions or parameter changes occurred.
The actual ordered source bytes and complete selection are verified by
the [aggregate record](WELLINGTON_GEOMETRY_METRICS.json).
The selection is independent of Caltech, SWG and Copydays.

Each original produced four known copies (192 queries). All methods
completed the 9,216 cross-partition pair challenge without a budget hit.
There were zero exact decoded-pixel duplicates among source images
and zero across the reference/query partitions.

## Detection of known transformations

| Transformation | dHash | pHash | Spatial SIFT/homography |
|---|---:|---:|---:|
| Half resize, JPEG quality 25 | 48/48 | 48/48 | 48/48 |
| Center crop, 60% per axis | 7/48 | 0/48 | 31/48 |
| Rotation 30° | 0/48 | 0/48 | 48/48 |
| Crop 50%, rotation, resize and JPEG | 0/48 | 0/48 | 10/48 |
| **All known copies** | **55/192 (28.6%)** | **48/192 (25.0%)** | **137/192 (71.4%)** |

The new spatial mode improves known-copy recovery by 42.7 percentage points
over dHash, but **this is not the whole story**. It misses 55 known copies,
including 38/48 of the combined transform. Four images lack usable
descriptors; 192 cross-partition pairs involve such images, still included
in denominators.

## Other-source workload

| Method | All returned candidates | Other-source within same location key | Other-source across location keys |
|---|---:|---:|---:|
| dHash | 369 | 47/576 (8.2%) | 267/8448 (3.2%) |
| pHash | 58 | 10/576 (1.7%) | 0/8448 (0.0%) |
| Geometry | 736 | 103/576 (17.9%) | 496/8448 (5.9%) |

There are 599 geometry candidates outside their known source, 103 within
and 496 across location keys. They cannot all be treated as verified false
positives, because different source captures can have legitimate shared
regions. The candidate workload is nevertheless substantial.

The predetermined assistant visual inspection covered six within-location
and six across-location candidates. Six within-location pairs appeared
to be distinct captures (same scenery but changed animals or capture
conditions); five across-location pairs appeared to be distinct scenes,
one was uncertain due to the image being heavily obscured. No independent
human adjudication was performed, and 587 other-source candidates remain
unreviewed. This is a candidate-only sample, not a precision estimate.

**Exploratory diagnosis after observing the contact sheets:** the cameras
often expose a standardized footer with brand, time and temperature
text. In all six across-location reviewed candidates, the majority of
geometric inliers were in the bottom 10% of *both* displayed images
(50 of 52 total inliers). This was also true for two of six within-location
pairs (70 of 230 inliers overall). This is direct measured evidence of
a plausible shared-footer confounder and a useful next design question;
it does not explain every candidate in the cohort. No footer mask was
applied or tuned as part of this evaluation.

## Reproduce

Get the pinned Wellington metadata archive as described in the protocol.
Install Finder's optional geometry extra and work in the ignored runs
directory. The evaluator downloads only the predetermined 48 images,
verifies bytes/dimensions and produces transformations locally.

```sh
python -m pip install -e ".[geometry]"
python experiments/wellington_geometry.py --metadata runs/wellington/metadata.zip --work runs/wellington/private --output runs/wellington/metrics.json
python experiments/render_wellington_review.py --work runs/wellington/private --output runs/wellington/review
python experiments/wellington_footer_diagnostic.py --work runs/wellington/private --output runs/wellington/footer_diagnostic.json
```

The raw frames, derived images, local IDs, visual sheets and individual
review decisions remain private. The public JSON adds the aggregate
visual review and post-outcome diagnostic to the automatically measured
results. Reproduction uses the same source cohort and fixed transforms;
the original run was performed with NumPy 2.3.5, Pillow 13.0.0 and OpenCV
4.14.0. The exact-pixel overlap was checked separately against the same
materialized images and incorporated into the reproducible evaluator.

Source: [Wellington Camera Traps, LILA BC](https://lila.science/datasets/wellingtoncameratraps);
Anton, Hartley, Geldenhuis & Wittmer (2018), *Monitoring the mammalian
fauna of urban areas using remote cameras and citizen science*, Journal
of Urban Ecology 4(1), CDLA permissive dataset.

## Consequence

The independent result supports higher recall for controlled crops and
rotations on previously unused real wildlife sources, but the spatial
method is currently **not a reliable automatic deduplication system**.
It detects shared scenery and camera-generated graphics. A potentially
useful next step is an explicit, user-reviewed footer/region exclusion
option, evaluated separately to ensure legitimate image evidence is not
silently discarded. Designs informed by Wellington must not claim this
same cohort as independent confirmation.
