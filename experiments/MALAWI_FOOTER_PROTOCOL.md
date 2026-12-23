# Independent Nkhotakota fixed-region challenge

Specified before downloading cohort images or computing matches. Source:
[Nkhotakota Camera Traps](https://lila.science/datasets/nkhotakota-camera-traps/),
Appel et al. (2025), [Ecological Applications 35(6), e70096](https://doi.org/10.1002/eap.70096),
CDLA permissive. The pinned June 2025 metadata archive is available from
[the dataset host](https://lilawildlife.blob.core.windows.net/lila-wildlife/nkhotakota-camera-traps/nkhotakota_camera_traps.json.zip).
Human images are excluded by the provider; additionally require all image
annotations to be either yellow baboon alone or cape bushbuck alone.

Select 12 metadata location keys, two sources of each class per location,
using the same SHA-256 rank (seed 42) as Wellington. Within each location
select four distinct calendar dates to avoid burst frames; no explicit
sequence identifiers exist in this metadata, so dates are a conservative
proxy, not verified independent capture events. Skip missing dates, invalid
paths and unsuitable raster sizes. No replacement after inspecting images
or matching outcomes. Require 48 unique decoded originals. Select only
by metadata, not apparent overlay, scene similarity or detection result.

Before scoring, inspect the contact sheet for footer layout. Retain all
sources regardless of layout, including any without visible footer.
Compare the exact previously specified rectangle (bottom 10%, normalized
raw raster) to full image matching using unchanged default thresholds.
Each query is a half-size JPEG quality 25 version of its source. This
preserves relative footer position. All 2,304 cross-partition pairs must
be processed in each mode. Report known-copy gains/losses, candidate
workload by location-key stratum, coverage, and source/exact-pixel checks.
Other-source pairs need not be genuine negatives. Do not infer population
precision or change the default. No source images or raw location IDs
will be published.

Pre-score compatibility amendment: the first downloads were two-frame
MPO containers (primary raster plus smaller auxiliary image). Accept
only an unambiguous primary frame matching metadata, with a smaller
second frame and raw orientation 1, as in the SWG preflight. Preserve
the bytes of the downloaded originals and report source formats. No
cohort or geometric matching setting was changed.

Second pre-score compatibility amendment: some files declare a
representative baseline MP primary image and an auxiliary large
thumbnail, but the thumbnail offset is unreadable. Accept this explicit
two-entry MP declaration only when the primary decodes and matches the
metadata dimensions/orientation. The primary is the only evaluated
raster; auxiliary images are not evaluated, and file integrity beyond
that raster is not certified. This retains the fixed cohort without
replacement; no matching outcomes have been computed.

Pre-score layout review: all 48 selected primary rasters display a
camera-generated strip at the bottom (brand/temperature/date/time),
sometimes with a logo extending slightly above the strip. Images
include color and infrared scenes. No layout-based exclusion, selection
change or region adjustment was made. This was a visual contact-sheet
review by the assistant, not a human-annotated overlay segmentation.
Cohort SHA-256: `9011c84e1c0235e6a5008a6b81f725a867043be4b3ebcb1e48688e2debd455d1`.
Ordered source-byte digest:
`47ee12ebfff3db4d18d658f5cc4a4f513cf2cd3fc12ce305aeb77cb54465d63c`.
