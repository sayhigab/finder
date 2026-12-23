# Camtrap DP metadata preflight

[Português brasileiro](CAMTRAP_DP.pt-BR.md)

Finder can inspect a local [Camtrap DP](https://camtrap-dp.tdwg.org/) 1.0.2
package before a classifier audit. This is a **limited metadata preflight**,
not a full Frictionless validator or an automatic image-manifest converter.

## Run

With Finder installed, point it at the local package descriptor:

```sh
finder-audit camtrap-dp --package runs/package/datapackage.json --output runs/package-preflight
```

The three standard CSV resources (deployments, media and observations) must
be UTF-8 files within the same package directory. The adapter supports the
pinned 1.0.2 profile/schema references used by the official example, not
arbitrary schema URLs, remote table resources or inline primary tables.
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
license is appropriate; no candidate is downloaded or turned into a manifest.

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

## Evidence and limitations

The [official tagged example](../experiments/CAMTRAP_DP_EXAMPLE.md) was
tested using only its four metadata files. Read the full [TDWG data
specification](https://camtrap-dp.tdwg.org/data/) and [metadata
specification](https://camtrap-dp.tdwg.org/metadata/) for standard
validation, licensing and publication requirements. Finder's output
contains only aggregate counts and checksums, not source IDs, coordinates,
dates, names, raw labels or media paths. Metadata files themselves can
contain sensitive locations and people; keep them local and review output
counts before sharing. Source licenses and public flags do not by themselves
authorize use of images.
