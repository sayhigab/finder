# Independent Wellington camera-trap copy challenge

Protocol fixed 2026-12-23 before accessing any selected image bytes. Finder's
SIFT/homography and hash parameters are frozen from the Copydays work.
No images or outcomes from this cohort may be used to tune those methods.

## Source and selection

Use the [Wellington Camera Traps](https://lila.science/datasets/wellingtoncameratraps)
dataset (Anton et al., 2018, *Monitoring the mammalian fauna of urban
areas using remote cameras and citizen science*, Journal of Urban Ecology
4(1)), distributed under CDLA permissive. The image labels apply to
whole sequences, not necessarily the individual image. Raw metadata-location
keys are not automatically distinct physical cameras.

Pinned metadata archive:
`https://storage.googleapis.com/public-datasets-lila/wellingtoncameratraps/wellington_camera_traps.json.zip`
SHA-256 `fea4a44eba4132f99322407112e46b05b2d4d6ec765f2ac637977c184590528e`.
The observed schema contains location, sequence, frame, image ID, relative
filename, dimensions and category IDs (cat=1, hedgehog=3). Selection uses
metadata only:

1. Require a unique sequence scoped to one location, exactly 3 frames
   numbered 0,1,2, with a single consistent category (cat or hedgehog)
   and unique image IDs. Choose frame 0, with dimensions >=512 in both
   axes and a safe relative JPEG filename.
2. Eligible locations have at least 2 distinct sequences of each category.
   Rank location keys by SHA-256 of `42:location:<id>`; choose first 12.
   Within each location/category rank sequences by SHA-256 of
   `42:sequence:<id>` and select first two. Total 48 reference images,
   four per location and 24 per sequence label.
3. Download only selected bytes from the official GCP image root
   `https://storage.googleapis.com/public-datasets-lila/wellington-unzipped/images/`.
   Verify decode, single JPEG frame, exact declared dimensions and distinct
   decoded RGB hashes. Fail if any selected row cannot be validated;
   do not substitute another image. Record cohort and ordered source-byte
   digests; never publish raw images, filenames, IDs, paths or locations.

## Independent generated positives and other-source pairs

From each decoded RGB original derive four known copy queries, no parameter
search or selective transformations:

- Half-width/half-height, Lanczos, JPEG quality 25.
- Center crop keeping 60% of each axis (integer crop removing floor(20%)
  from each edge).
- Rotate 30 degrees without interpolation of the original orientation
  metadata: Pillow bicubic interpolation and expanded black canvas.
- Center crop keeping 50% of each axis (floor 25% each edge), rotate 25
  degrees with expanded canvas, resize half on each axis and JPEG quality 40.

PNG lossless output for crop and rotation, JPEG for the other two; no
upscaling, crop coordinates use decoded raster space, no EXIF normalization.
The manifest uses one reference partition and one generated query partition;
these are intentional copy challenge splits, not independent model training
or test partitions. Full cohort: 48 originals and 192 transformed queries,
9,216 cross-partition pairs, 192 known source matches; other-source pairs
are **not automatically confirmed negatives**. Some are real near-duplicate
frames of the same background from different sequences.

Run unchanged dHash/pHash threshold 6 and unchanged SIFT/homography v1
with 100,000 pair/candidate budgets; require each search to be complete.
Report per-method and per-transform known-source recall, candidate totals,
other-source hits within-location versus across-location with explicit
denominators, and ranking burden. Do not claim population precision or
negatives from sequence labels. Report exact-pixel duplicates and any
featureless pairs; no removal. Review a deterministic sample of up to
12 geometry-candidate other-source pairs, six within-location and six
across-location (or all if fewer; no quota reallocation), ranked by
SHA-256 of `42:review:<reference ordinal>:<query ordinal>`. Visual inspection
by the assistant is provisional, not a blinded independent human review;
retain uncertain or unreviewed cases and do not compute a precision estimate
from a candidate-only sample.

This evaluates known transformations on previously unused wildlife
source images; it does not evaluate all real-world editing or prove
leakage, accuracy, or correct animal labels. No real photos or raw
location information may be committed.
