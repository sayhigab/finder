# Camdeboo fixed future-window metadata challenge

Source: [Snapshot Camdeboo, season 1](https://lila.science/datasets/snapshot-camdeboo),
CDLA-Permissive. Metadata ZIP only, not the 33 GB photo archive.
Archive SHA-256: `76028ae41aeb7bbc186031d427bf355a4a5e9016a2616d0ed54223efb26604bc`.
Member `SnapshotCamdeboo_S1_v1.0.json` SHA-256:
`a94e819183ba725864ffb6d215bb9547c0464618135e2215af7e38e36f7a6f91`.

This is a different park from Karoo, within the same wider Snapshot Safari
protocol. The publisher lists 12,132 sequences and 30,227 images, while this
pinned metadata contains 30,551 image records and 30,717 annotation records.
Metadata records are not proof that the photographs are available (the
publisher removed human images while keeping their labels). No images are
opened, no individual annotation labels are used for selection, and nothing
is inferred from filenames. The question is eligibility for a future-time
test at the same camera group, not species classification accuracy.

Before calculating results:

1. Verify unique image records, complete one-based frame positions, one
   declared location per event and sequence cardinality. Reject structural
   ambiguity; invalid/missing or reversed recorded times stay unknown.
2. Convert strictly formatted naive recorded times to integer seconds with
   no inferred timezone or hardware synchronization. Only intervals in the
   same declared location and recorded-clock domain are comparable.
3. In each domain with at least five valid events, choose a fixed future
   test window at the start time of the last ceil(20%) of events sorted by
   start time. Assign all events starting at or after the cutoff to test
   (ties stay together); earlier-starting events are initial training
   candidates, including any that straddle the boundary. Unknown-time
   events and domains with fewer than five valid events are not assigned
   training or test; mark them validation for this illustrative CSV.
4. Never change the test set across gaps. Compare initial training pool,
   strict chronology (training end < first test start), then the fixed
   inclusive elapsed-time exclusion thresholds 0, 60, 600, 3600, 86400
   seconds. An earlier training event is retained only if its gap to the
   earliest test start is greater than the threshold. Count training events
   touching/straddling the boundary, later starts, missing comparable
   clocks, groups losing all eligible training, and fixed test events with
   chronological training support. Do not tune the threshold to maximize
   coverage or accuracy. Report domain and event support separately.
5. Independently verify each gap using direct pairwise interval comparisons
   against the fixed test events, not the boundary shortcut. Publish only
   aggregate counts, source hashes and code, never event IDs, timestamps,
   source coordinates, private split plans or images.

The design draws on the fixed-test/gap principle in
[scikit-learn TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).
Its gap is measured in rows, not elapsed time; irregular camera triggers
require a different unit and whole-event boundaries. No upstream code is
copied. This metadata-only experiment will not assert independence, a
recommended split, a new model result or accuracy improvement.

## Structural stop and pre-analysis amendment

The original strict gate stopped before any chronological assignments or
gap outcomes. A complete structural inventory found exactly one event with
two records at positions 1 and 3 although three frames were declared;
12,131 events have complete one-based membership, all have a single
location, and no repeated frame positions were found. Do not reconstruct
the missing frame or use the shortened interval as complete. We preserve
this event in the metadata-only inventory with unknown clock and the unused
validation partition, and apply the unchanged fixed-window rule to the
remaining structurally complete events. Any other structural ambiguity
still stops the run. This documented amendment follows the structural
check only; no gap counts or model outcomes were inspected.

## Clock availability stop and independent fallback

All 30,551 metadata records have an empty `datetime` string, so the
12,131 structurally complete events also lack usable recorded times.
The 12,132 events are consequently ineligible for the fixed future-window
test, and the CLI correctly refuses a plan with neither train nor test.
No zero-gap risk or absence of leakage can be concluded. The negative
preflight is preserved. For an independent metadata-only fallback, choose
the smaller, publicly documented [Snapshot Kgalagadi](https://lila.science/datasets/snapshot-kgalagadi)
season 1 (same CDLA-Permissive terms) based on its stated 3,611 sequences
and 10,222 images, not on any gap or model outcome. Apply the unchanged
chronological rule if and only if structural and clock support permits.
Do not substitute inferred times from filenames if the fallback also lacks
them.

Fallback archive pinned before calculating gaps: Kgalagadi ZIP SHA-256
`eccad79e09a6afa6e083b7d15a051f5b6443263ca894bf0882fb8691b8877dee`,
member `SnapshotKgalagai_S1_v1.0.json` (publisher's literal spelling)
SHA-256 `16e013fef2e45a6504b8a0d2e3b681a136a11d4737a129b277929e44c0f4966d`.
Preliminary structural inventory: 3,611 complete one-based events at
20 locations, 10,357 image records, 10,402 annotations, all recorded
time strings syntactically formatted. No actual gaps or labels inspected
before this lock. Metadata image count and publisher image availability
count are distinct as above.
