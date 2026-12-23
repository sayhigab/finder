# Independent GBIF publisher package preflight

Source: [Monitoreo comunitario por fototrampeo en la vereda Esperanza,
La Macarena (Meta) - FPV Amazonía, version 8](https://ipt.biodiversidad.co/sib/resource?r=fpva_fototrampeo&v=8),
December 9, 2026. Published by Junta de Acción Comunal Vereda Esperanza
with Instituto Humboldt. The source data and media are CC BY-NC 4.0.
This experiment uses metadata only for noncommercial research. No
source tables, identifiers, coordinates, private split assignments,
images or media URLs are redistributed.

## Interoperability check

The original [publisher archive](https://ipt.biodiversidad.co/sib/archive.do?r=fpva_fototrampeo&v=8)
was downloaded and pinned by SHA-256. The previous Finder version
rejected its GBIF 1.0 profile before reading any table. We then inspected
official schema snapshots from [GBIF](https://rs.gbif.org/data-packages/camtrap-dp/1.0/table-schemas/media.json)
and the [TDWG 1.0.2 release](https://github.com/tdwg/camtrap-dp/tree/1.0.2).

All 24 machine-readable consumed field definitions (5 deployment, 6
media, 13 observation) and primary/foreign keys match in these
snapshots, after removing descriptive text/example fields.
There are differences outside this narrow check: GBIF declares only
empty strings as missing; TDWG also declares NA/NaN/nan. The profile
JSON schemas are not identical. At the time of this experiment, Finder's limited reader treated blank
values as missing; later versions normalize the pinned profile's declared
missing tokens. It rejects unsupported required values; neither
of its local profiles is a complete standard validator.

The new mapping recognizes the explicit GBIF 1.0 profile and exact
HTTP/HTTPS resource schema identifiers alongside existing TDWG
1.0.2 references. Mixed/unknown profiles or remote CSV paths are still
rejected. Schema URLs are not dereferenced at runtime. The original
unmodified publisher descriptor and tables passed Finder's limited
preflight. Profile family/version and source hashes are recorded.

## Metadata and eligibility

| Diagnostic | Count |
|---|---:|
| Deployment records | 82 |
| Distinct declared location keys | 36 |
| Distinct declared camera device keys | 42 |
| Media/image records | 21,396 |
| Media-level observations | 21,396 |
| Observations without event ID | 21,396 |
| Repeated media reference values | 13 |
| Media timestamps outside declared deployment | 882 |
| Valid normalized box rows | 13,452 |
| Missing box rows | 5,977 |
| Partial box rows | 1,393 |
| Invalid box rows | 574 |
| Media marked nonpublic | 21,396 |
| Eligible public single-animal box/event candidates | **0** |

There are valid coordinate rows, but all media are marked nonpublic
and event IDs are absent. An importer must not fabricate event IDs
or infer that a valid box makes an image available for training.
Consequently **no photos were requested or opened**, and no model was
run. Out-of-period times are review flags, not proof of a particular
error or device fault. Valid normalized geometry is not proof that
a box is accurate on the underlying raster.

## Why location and device identities are different

Following the [predeclared illustrative protocol](GBIF_CAMTRAP_PROTOCOL.md),
we ran two locally generated whole-deployment assignments, using
fixed SHA-256 ordering and 60/20/20 floor-based allocation. They are
not the publisher's split; no training or inference is performed.

| Assignment key | Train/val/test key counts | Train/val/test media | Cross-split location keys | Cross-split device keys |
|---|---:|---:|---:|---:|
| Deployment | 49/16/17 | 11,549/4,087/5,760 | 19 | 14 |
| Location | 21/7/8 | 16,851/1,212/3,333 | 0 | 2 |

Grouping by location removes the location-key overlap by construction
but two declared camera-device keys still span partitions. It also
produces a large media imbalance. This shows why distinct location
and device diagnostics matter; it is not a recommendation to optimize
these particular splits. Both have zero cross-split exact media
reference values; this does **not** verify pixel uniqueness. Zero
cross-split event ID overlap is uninformative because every event ID
is missing. Neither condition proves split independence.

## Reproduce

Download version 8 to a private directory without changing the
archive. For a byte-identical reproduction of the original JSON, use
Finder commit `318fd94cd07035defd7c22b6cd93f87df925000c`; newer versions
add diagnostics and updated missing-value handling. Then run locally:

```sh
python experiments/gbif_camtrap_preflight.py --archive runs/colombia/v8.zip --work runs/colombia/reproduction --output runs/colombia/metrics.json
```

The script checks the archive digest, reads only the expected four
members, and creates local private split plans and aggregate JSON.
Optional `--schemas` accepts the locally downloaded official GBIF
and TDWG profile/schema snapshots with the filenames and hashes in
the script; this adds the machine-readable comparison to the output.
The [aggregate results](GBIF_CAMTRAP_METRICS.json) contain only counts
and fingerprints. The original publisher data are not packaged.

This is an independent test of metadata interoperability, not a
benchmark of classifier accuracy, box annotation quality or physical
camera identity. The GBIF image-import path was checked with synthetic
local bindings only.

A [joint location/device component follow-up](GBIF_COMPONENTS_RESULTS.md)
uses the same archived data and fixed splits, not an independent dataset.
