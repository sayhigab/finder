# Microscopy site and channel inventory

[Português brasileiro](MICROSCOPY_SITES.pt-BR.md)

Use this metadata-only preflight after [well metadata review](MICROSCOPY_WELLS.md).
It detects channel-level coverage problems without fetching or decoding images.
Provide three UTF-8 CSV files with these exact headers:

```csv
plate_id,well_id,split
P1,A01,train
P2,A01,test
```

```csv
acquisition_id,plate_id,well_id,site_id,channel_id,file_reference
A1,P1,A01,1,DNA,relative/or/opaque_reference_1.tif
A1,P1,A01,1,RNA,relative/or/opaque_reference_2.tif
```

```csv
channel_id
DNA
RNA
```

The well plan is the **declared inventory scope**, not necessarily the entire dataset.
Use one row per physical plate/well; a well belongs to exactly one split.
An acquisition ID distinguishes repeat imaging. A site is local to its
acquisition, plate and well. All channels for that site share its well's split.
Channel IDs are explicit and case-sensitive; no biological labels are inferred.
The file references are opaque strings, compared exactly, never opened. Use a
consistent reference namespace. Choose the channel contract appropriate to the
acquisition; do not mix incompatible channel protocols in one invocation.

```sh
finder-audit microscopy-sites --metadata wells.csv --inventory images.csv --channels channels.csv --output runs/site-audit
finder-audit render-metadata-report --run runs/site-audit --output runs/site-audit-pt --report-locale pt-BR
```

Output: aggregate JSON, offline HTML, and provenance with three input hashes.
Coverage separates declared wells without any listed files, unbound inventory
rows, repeat acquisitions, observed sites, missing expected channel slots,
unexpected channels, duplicate channel slots, reused references (including
cross-partition references), and a histogram of observed sites per
acquisition/well. A complete observed site has exactly one record per expected
channel, no unexpected channels and no reused reference. Whole unobserved
sites cannot be inferred from this inventory; a zero overlap when only one
split has data is not evidence of independence. Empty inventory is valid but
not complete. Files may be URLs, but are not accessed.

Each input is capped at 64 MiB and 500,000 rows; fields are nonempty,
case-sensitive and at most 256 characters (references up to 2,048).
Expected channels must be unique (1–64). No IDs or file references are
exported. This does not validate pixel content, image availability,
segmentation, model accuracy or biological independence.

[Real CPJUMP1 public-object listing check](../experiments/CPJUMP1_SITES_RESULTS.md).

For bounded decoding of explicitly selected local grayscale TIFF channels,
see [TIFF channel preflight](MICROSCOPY_TIFFS.md).
