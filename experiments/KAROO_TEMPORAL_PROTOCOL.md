# Fixed metadata-only temporal proximity study: Snapshot Karoo

No photographs or model predictions will be accessed. Use the pinned
[Snapshot Karoo season 1](https://lila.science/datasets/snapshot-karoo)
archive and metadata digests from [KAROO_SEQUENCE_RESULTS.md](KAROO_SEQUENCE_RESULTS.md).
The source contains recorded naive datetime strings without UTC offsets.
Do not assign a timezone or infer timestamps/clock resets from file names,
barcodes, labels or camera IDs. This study uses within-location differences
in the *recorded naive local clock* as an explicitly declared comparison
basis, not a verified shared physical clock. A location may have camera
replacements, resets or drift; these are not independently verified.

The event unit is the supplied sequence ID. Require a unique declared
location within each event, complete one-based frame numbers and declared
frame count. Parse exact `YYYY-MM-DD HH:MM:SS` calendar strings from image
metadata; subtract a naive 1970-01-01 epoch without timezone conversion,
using integer seconds. A missing, invalid, pre-epoch or decreasing timestamp
in ordinal order marks the entire event's time unknown (do not drop the
event or interpolate). Clock basis is the same declared recorded-naive
basis within each location; never compare locations, even if their clock
labels match. For a valid event use closed bounds from first/last
recorded frame time. Equal frame timestamps are allowed.

Audit three unchanged assignments:
1. The locked 80-event Karoo image-benchmark cohort, with training events
   mapped to train and both seen and held-out events mapped to test.
2. All 14,889 source event records under the earlier fixed illustrative
   sequence split (SHA256 ranking `42:sequence:<seq_id>`, 60%/20%/remaining).
3. The same full source events under the earlier fixed illustrative
   location split (SHA256 ranking `42:location:<location>`, same proportions).

Only group, event, declared split and recorded time participate. Source
labels, coordinates, individual IDs, per-event times and images are not
published. Unknown-time and incomparable same-location pairs must be
counted and distinguished from observed distant events. Never silently
discard a source record or alter any assignment.

For each unordered partition pair, count all comparable event pairs in
the same declared group and clock basis and those separated by at most
0, 60, 600, 3600 and 86400 seconds (inclusive), using the nonnegative
gap between closed intervals. Also count unique participating events
on each side and groups with any pair. Thresholds are cumulative, not
bins or optimized values. Count zero gap for overlapping or touching
intervals. Independently calculate all pair distances using blocked
integer array differences; compare every threshold, support and
denominator. This is an exploratory recorded-clock diagnostic; no
same-individual conclusion, confirmed leakage, biological independence,
accuracy, or recommended universal time-gap threshold.
