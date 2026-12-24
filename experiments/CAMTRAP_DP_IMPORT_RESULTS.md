# Camtrap DP 1.0.2 example: real-media import

This is an interoperability check against the public, versioned TDWG
example derived from the Research Institute for Nature and Forest
(INBO) MICA study, not an independent model benchmark.
[Fixed protocol](CAMTRAP_DP_IMPORT_PROTOCOL.md) ·
[Prior metadata validation and pinned hashes](CAMTRAP_DP_EXAMPLE.md) ·
[Tagged source](https://github.com/tdwg/camtrap-dp/tree/1.0.2/example) ·
[Example documentation](https://camtrap-dp.tdwg.org/example/).

The descriptor declares [CC0-1.0](https://creativecommons.org/publicdomain/zero/1.0/)
for data and [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) for
media. INBO is identified as rights holder and publisher. Attribution:
INBO, *MICA - Muskrat and coypu camera trap observations in Belgium,
the Netherlands and Germany*, as used in the TDWG Camtrap DP 1.0.2
example. No original photo, adjusted photo or crop is redistributed.

| Stage | Count |
|---|---:|
| Source image records | 423 |
| Conservative public box/event candidates | 20 |
| Candidate deployments / locations / cameras | 1 / 1 / 1 |
| Candidate events / declared taxa | 2 / 1 |
| Largest candidate event | 10 images |
| Candidate pool local relative paths | 10 |
| Preselected local public JPEGs fetched | 3 / 3 |
| Reviewed and imported | 3 / 3 |
| Actual image dimensions | 2048 × 1440 (all three) |
| Selected split (train / validation / test) | 0 / 0 / 3 |
| Selected locations / events / declared taxa | 1 / 1 / 1 |
| Imported bytes | 874,808 |
| Independent bytes, pixels and box checks | 3 / 3 |

All three images show a visible heron-like bird within the declared
box, consistent with the source genus-level annotation, with no people
visible. Full-frame and boxed-region review was provisional and
AI-assisted, not an independent ornithological determination. The
source genus-level label was preserved as supplied; no species
was inferred. All three came from the same event. The other
seventeen candidates were not downloaded; no nonpublic or remote
Agouti media were accessed. Import retained the original JPEG bytes.

The independent verifier used source-file hashes, source split and
label, bijective location/event aliases, exact rational pixel-edge
arithmetic and RGB pixel-digest comparison. Running the ordinary scan
completed with zero cross-split candidates, groups or exact pixel
overlap. This is **vacuous**: all imported images are in test and the
cross-split search performed zero comparisons. It is not evidence
of independence or duplicate-detection accuracy. A negative run using
a declared-nonpublic media ID with a nonexistent local file was rejected
by the candidate gate, before any local image read; no partial dataset
was created and the run recorded FAILED.

## Why count eligible units?

The source has four deployments, but only one contributes any
conservative candidates. The new aggregate `candidate_support` reports
images, deployments, locations, devices, events, taxa, missing IDs,
largest event and single-event/known-location taxon counts for this
subset. In the illustrative split, all 20 candidates and the sole taxon
are in test; train and validation have no eligible candidates. The
importer's `selected_support` makes the same distinction on selected
rows. Counts of declared events are not counts of independent
observations. The HTML preflight uses the same aggregates in English
and Brazilian Portuguese without exposing identities.

## Reproduce locally

Place the four exact tagged metadata files in
`runs/dp-real/package/`. Install Finder; run the locked preparation:

```sh
python experiments/camtrap_dp_import_check.py prepare --output runs/dp-real
```

This downloads only the three preselected public relative files from
the official source and produces private review images. Review the
full frames and boxes, verify permission, and create your own
`reviewed.csv` using [the import guide](../docs/CAMTRAP_DP.md). The
script never marks a photo reviewed. Exclude ambiguous rows and
record attrition instead of replacing them.

```sh
finder-audit camtrap-dp --package runs/dp-real/package/datapackage.json --split-plan runs/dp-real/splits.csv --output runs/dp-real/preflight
finder-audit import-camtrap-dp --package runs/dp-real/package/datapackage.json --split-plan runs/dp-real/splits.csv --image-map runs/dp-real/reviewed.csv --image-root runs/dp-real/local --output runs/dp-real/import
python experiments/camtrap_dp_import_check.py verify --output runs/dp-real --review runs/dp-real/reviewed.csv --run runs/dp-real/import
finder-audit scan --manifest runs/dp-real/import/dataset/manifest.csv --output runs/dp-real/scan
```

This check validates local interoperability for a small specific
source. It does not validate the full Camtrap DP specification,
all image formats, source taxonomy, or any classifier.
