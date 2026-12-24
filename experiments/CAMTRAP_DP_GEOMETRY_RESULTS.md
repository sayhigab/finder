# Exact normalized geometry: Camtrap DP metadata regression

Previously, the metadata preflight accepted right/bottom edges up to
`1 + 1e-9` in binary floating point, while the reviewed-image importer
required exact decimal bounds and limited precision. This could advertise
a candidate that failed only later during import. The new preflight and
import share a bounded exact rational parser, with no tolerance or
clipping. This is a data-contract correction, not a claim that barely
out-of-bounds boxes indicate visibly bad annotations.

## Fixed sources and independent check

Re-use two previously pinned metadata packages without modifying files:
[TDWG 1.0.2 example](CAMTRAP_DP_EXAMPLE.md) (data CC0) and
[GBIF Colombia version 8](GBIF_CAMTRAP_RESULTS.md) (noncommercial
metadata research, CC BY-NC 4.0). The source hashes are checked against
the earlier artifacts. No photos are accessed. No private source IDs, coordinates,
individual observations or source files are distributed. The independent reference parses raw CSV decimal strings and
uses 512-digit Decimal sums after bounded input validation; Finder uses
exact Fractions. Each row is compared, and aggregate classifications and
row counts must agree. Legacy tolerance is also calculated independently.

| Check | TDWG | GBIF Colombia |
|---|---:|---:|
| Observations | 549 | 21,396 |
| Missing box | 529 | 5,977 |
| Partial box | 0 | 1,393 |
| Previously valid | 20 | 13,452 |
| Exactly valid | 20 | 13,410 |
| Out of bounds under exact rule | 0 | 616 |
| Formerly valid, now out of bounds | 0 | 42 |
| Other complete invalid states | 0 | 0 |
| Conservative public candidates | 20 | 0 |

All 21,945 classifications agree with the independent decimal reference.
Among the 42 changed rows, one right edge and 41 bottom edges exceed 1
by only **2.3 × 10⁻¹⁸ to 5 × 10⁻¹⁷** in normalized coordinates. Such
overruns are consistent with decimal representations derived from
floating-point arithmetic; their true cause is not independently known.
They are tiny metadata boundary discrepancies, not evidence of 42
incorrect animal boxes. The source is unchanged and no boxes are
silently repaired. All Colombian media remain declared nonpublic and
none are candidates. The previous historical counts are preserved as
the earlier behavior, not rewritten.

Synthetic regressions cover exact edge adjacency, subpixel-positive
extents as small as 1e-128, negative origins, zero or negative extent,
overruns smaller than float precision, malformed/nonfinite inputs and
precision caps. A synthetic near-boundary candidate now fails the
metadata gate before any image decoding, with no partial import.
The prior three-photo TDWG import remains supported.

Reproduce locally with both original metadata directories and Finder
installed:

```sh
python experiments/camtrap_dp_geometry_check.py --tdwg runs/tdwg/package --gbif runs/gbif/package
```

The verification prints only aggregates. This is a narrow geometry
check, not full Camtrap DP conformance or evidence of classifier
accuracy, independent samples, visual correctness or licensure.
