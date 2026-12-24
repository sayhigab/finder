# Camtrap DP metadata preflight and reviewed local import

[Português brasileiro](CAMTRAP_DP.pt-BR.md)

Finder can inspect a local [Camtrap DP](https://camtrap-dp.tdwg.org/) package (TDWG 1.0.2 or GBIF 1.0) before a classifier audit. This is a **limited metadata preflight**,
not a full Frictionless validator or an automatic image-manifest converter.

## Run

With Finder installed, point it at the local package descriptor:

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --output runs/package-preflight
```

The three standard CSV resources (deployments, media and observations) must
be UTF-8 files within the same package directory. The adapter supports the
pinned TDWG 1.0.2 references and explicit GBIF 1.0 profile/table-schema
identifiers, not arbitrary or mixed schema families, remote table
resources or inline primary tables. The checked fields and keys match
for this limited subset; missing-value conventions differ (TDWG treats
empty, NA, NaN and nan as missing; GBIF only empty). Full profile
equivalence is not claimed.
Additional resources are ignored. Each metadata input is limited to 64 MiB
and each CSV to 500,000 rows. The command reads resource bytes locally, records
their SHA-256 digests, and produces `camtrap_dp.json` and `run.json`. It does
not open media, follow URLs or load a classifier.

The preflight checks primary and foreign keys, timestamps and source
relationships; counts declared location and camera-device identities
separately; counts missing IDs, reused events, repeated media references,
clock anomalies, observation levels/types, and normalized box geometry.
It reports possible single-box image candidates only when a declared-public
image has one direct animal observation with a scientific name, a valid
normalized box, a linked event scoped to one deployment, in-range timestamp
and no human or vehicle observation associated with that event in the
available metadata. Event observations are not projected onto frames.
There is no guarantee the underlying image, label, event, annotation or
license is appropriate; the preflight never downloads or converts candidates.

## Exact normalized box geometry

Preflight and import use the same decimal-to-rational validation. Each
complete coordinate must be a finite decimal number with at most 256
characters, 64 coefficient digits and an absolute decimal exponent
at most 128 (scientific notation is supported). The origin must be
nonnegative; width and height must be positive; the exact right and
bottom edges must not exceed 1. No floating-point tolerance or clipping
is applied. Profile-specific missing tokens are handled before validation.

The legacy `box_rows` summary remains missing/partial/invalid/valid.
`box_validation_details` distinguishes missing and partial boxes,
invalid numeric input, unsupported precision, nonpositive extents,
out-of-bounds geometry and valid boxes. The candidate gate uses the
same exact rule, before decoding selected images. For imports, valid
coordinates become enclosing whole-pixel edges. Extremely small
positive boxes remain positive. An out-of-bounds flag, including
a tiny decimal overrun, is a review signal, not verified visual harm;
the source metadata is never changed.

[Independent exact-geometry check](../experiments/CAMTRAP_DP_GEOMETRY_RESULTS.md).

## Check an existing split plan

If you have a whole-deployment assignment, provide a separate CSV with
`deploymentID,split`. Every source deployment must appear exactly once, with
one of `train`, `validation` or `test`. Use your own private identifiers;
there is no automatic split generation.

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --split-plan runs/package-splits.csv --output runs/package-split-preflight
```

The report counts location ID, physical camera-device ID, exact media
reference and reused event ID overlap across the supplied partitions.
Missing identities and absent partitions are reported separately. Whole-
deployment assignment is an explicit restriction of this first adapter;
it does not test a media-level split. A reused identifier is a diagnostic
flag, not proof of duplicate pixels or model exposure. Zero overlap is
not independence. Without a plan the result is null, not zero overlap.

## Assess joint location/device constraints

In every preflight, `location_device_components` summarizes the connected
groups of deployments sharing either nonmissing locationID or cameraID.
Field namespaces are separate: a device string matching a location string
does not imply a link. Reused keys connect transitively, so all deployments
in a component must stay together to keep both recorded identities disjoint.

Check the number of image-bearing groups, largest component support and
the fraction of all images in the largest component. If fewer than three
groups contain images, a three-way nonempty image split retaining every
image is impossible under these links. Missing identities and support in
affected groups are reported separately; blank identities never create a
link. With a supplied plan, the component-level `split_plan` counts crossing
groups and records belonging to them (not duplicate counts). Without a
plan it is null. No assignments or graph membership are exported, and no
split is generated. Additional event/media-reference constraints, physical
identity errors, label balance and image content are not covered by this
graph. See the [Colombian follow-up](../experiments/GBIF_COMPONENTS_RESULTS.md).

## Count support among eligible candidates

The aggregate `candidate_support` distinguishes eligible images from
declared deployments, location IDs, device IDs, events and categories.
Missing locations and devices are counted separately, and the largest
event count shows how many images may represent one event. Categories
with one event, no known locations or just one known location are
counted without publishing their names. A supplied split adds the
same counts per partition, including candidate categories absent from
candidate train; without a plan, the per-split result is null.
The import's `selected_support` repeats these diagnostics only for
the explicitly selected subset. This is declared support, not proof of
independence, visibility, readiness or accuracy. An import containing
only test images has no cross-split comparison to evaluate.

## Build a private image manifest (opt-in)

After checking the metadata and your permissions, create a **reviewed local
image map**. This CSV explicitly identifies which existing local image file
you have verified corresponds to each selected mediaID. Example identifiers
below are illustrative; replace them with IDs from your package:

```csv
mediaID,image
your-media-1,session-a/photo1.jpg
your-media-2,session-b/photo2.jpg
```

The paths are relative to `--image-root`, not to the package descriptor;
absolute paths, traversal and symlink escapes are rejected. Your split plan
must cover every deployment, and your selected images must include a test
sample. Run:

```sh
finder-audit import-camtrap-dp --package runs/package/datapackage.json --split-plan runs/package-splits.csv --image-map runs/reviewed-images.csv --image-root runs/local-photos --output runs/imported
finder-audit scan --manifest runs/imported/dataset/manifest.csv --output runs/imported-scan
```

Only the explicitly selected public single-box animal candidates described
above are supported, with a nonempty locationID and local single-frame
JPEG/PNG matching the declared media type. Files with EXIF rotation are
rejected to avoid ambiguous annotation geometry. The adapter rounds the
left/top down and right/bottom up in the decoded image's pixel coordinates;
it does not clip out-of-bounds boxes or fabricate labels. The whole-deployment
split remains unchanged. Location and event aliases hide raw identifiers,
preserving grouping within this import only (aliases are not stable across
different selections). MediaID order determines the local image aliases.

The output contains `dataset/manifest.csv`, selected original image copies
under `dataset/images/`, a count-and-hash `camtrap_import.json` and `run.json`.
Limits: 10,000 images, 64 MiB and 40 million pixels per image, 2 GiB total.
Every selected row must pass; a validation failure leaves no final dataset.
No remote media or schema access, automatic label propagation, or automatic
split generation occurs. The image map is your declaration of correspondence,
not independent proof that the files depict the recorded species. The
preflight scope and duplicate-byte count do not establish pixel uniqueness;
run the dataset scan and review its candidate queue before any model audit.

**Keep the dataset private:** image bytes are preserved, including embedded
metadata such as EXIF; scientific names are included in the manifest and may
identify sensitive taxa. A public flag is not a license or a privacy review.
Do not commit these inputs or results to GitHub. Synthetic local fixtures
test the import, rejection paths and resulting manifest through the CLI
and scan. A separate [three-photo real import](../experiments/CAMTRAP_DP_IMPORT_RESULTS.md) also checks original bytes and pixel geometry.

## Evidence and limitations

The [independent GBIF publisher export](../experiments/GBIF_CAMTRAP_RESULTS.md) checked 21,396 media records from 82 deployments. No images were eligible (all explicitly nonpublic, no event IDs). A location-key split illustration eliminated location overlap but left two camera-device keys shared across splits. This tested metadata only.

The [official tagged example](../experiments/CAMTRAP_DP_EXAMPLE.md) was
initially tested using its four metadata files; the separate real-media
regression is scoped to three public reviewed photos from one event. Read the full [TDWG data
specification](https://camtrap-dp.tdwg.org/data/) and [metadata
specification](https://camtrap-dp.tdwg.org/metadata/) for standard
validation, licensing and publication requirements. The metadata preflight output
contains only aggregate counts and checksums, not source IDs, coordinates,
dates, names, raw labels or media paths. Metadata files themselves can
contain sensitive locations and people; keep them local and review output
counts before sharing. Source licenses and public flags do not by themselves
authorize use of images.

For the alternative COCO Camera Traps format, see [metadata preflight](COCO_CAMTRAP.md).

[HTML report walkthrough](METADATA_REPORT.md)
