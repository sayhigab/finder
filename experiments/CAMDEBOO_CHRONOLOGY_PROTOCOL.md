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
