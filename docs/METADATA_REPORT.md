# Metadata reports: how to try them

[Português brasileiro](METADATA_REPORT.pt-BR.md)

Finder produces a local, offline HTML report for `coco-camtrap`,
`camtrap-dp` and `iwildcam`, alongside the canonical aggregate JSON.
No server, account or model is needed.

## Generate and open a report

Install Finder using [the install guide](INSTALL.md), then choose the
command matching your metadata format:

```sh
finder-audit coco-camtrap --metadata runs/local/annotations.json --split-plan runs/local/splits.csv --report-locale en --output runs/cct-report
finder-audit camtrap-dp --package runs/local/datapackage.json --split-plan runs/local/deployments-splits.csv --report-locale en --output runs/camtrap-report
finder-audit iwildcam --metadata runs/local/metadata.csv --report-locale en --output runs/wilds-report
```

Omit the optional plan for COCO and Camtrap DP if you do not have one.
The report explicitly says overlap was not evaluated. The plan formats
differ: see [COCO Camera Traps](COCO_CAMTRAP.md) and
[Camtrap DP](CAMTRAP_DP.md).

Open `report.html` in the output directory in a modern browser.
The report shows record counts, split support, cross-partition
indicators, joint components when available, category support by
annotation scope in COCO, and selected detailed counts. Wider tables
scroll horizontally. The aggregate JSON contains complete diagnostics.
No raw identifiers, class names or file references are displayed.
Neither zero overlap nor category coverage certifies independent data.
Review aggregates before sharing them.

## Re-render an existing run

```sh
finder-audit render-metadata-report --run runs/cct-report --report-locale pt-BR --output runs/cct-report-pt
```

The original FINISHED run, configuration and canonical JSON checksum
are checked before writing a new HTML report and run record. No original
metadata or media are reopened; earlier compatible records can be
rendered, but fields absent from those reports are not reconstructed.
Hashes detect modification, not authenticity.

## Validation

We generated reports from the actual
[Snapshot Karoo](../experiments/KAROO_SEQUENCE_RESULTS.md) and
[La Esperanza](../experiments/GBIF_COMPONENTS_RESULTS.md) metadata,
opened locally in offline Chromium at 1280 and 390 pixel widths,
and verified table containment and separate scrolling for wide tables.
Both report languages and integrity-checked re-rendering were tested.
iWildCam workflow validation uses synthetic metadata, not an official
full-dataset evaluation.

The [Finder design system](../DESIGN.md) also guides classifier reports
and candidate review. The model comparison shows labeled metrics on
mobile without hiding unseen-camera accuracy.
