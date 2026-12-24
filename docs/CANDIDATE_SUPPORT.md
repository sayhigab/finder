# Candidate support by event

A large number of similar-image pairs may represent very few capture events.
After a `scan` or `scan-geometry` completes, count the returned candidates
both as frame pairs and as unique **distinct declared event pairs**.

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --output runs/support
```

Use the exact manifest and local image files from the original scan. The
finished run's recorded configuration, scan artifact, manifest and ordered
image bytes must match. These are local integrity fingerprints, not
cryptographic authentication of the author or a proof of training history.
The command does not search for any new candidates or change images or splits.
It verifies local image bytes and the manifest's geometry, but does not perform
inference.

An optional complete review CSV (from the existing review queue or offline
review page) adds supplied decisions; it must retain every candidate with
unchanged identities and measurements. Omit it to count all as unreviewed:

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --review reviewed.csv --output runs/review-support
```

The unordered pair of `(group, sequence)` keys is counted once, regardless
of how many frame pairs or split combinations contributed. Frames of one
declared event that cross splits are counted separately, not as distinct
event pairs. An event pair with heterogeneous review annotations (including
unreviewed entries) is reported as mixed; no majority vote or duplicate
inference is performed.

## Optional clock table

Supply a CSV containing exactly one row for **every** declared
`(group, sequence)` key in the manifest, even events without a candidate.
Keys must match the manifest after its normal parsing. Declare all three
clock fields or leave all three empty:

```csv
group,sequence,clock_id,start_seconds,end_seconds
camera-a,event-1,recorded-clock-a,100,105
camera-a,event-2,recorded-clock-a,165,170
camera-b,event-1,,,
```

Times are canonical nonnegative integer seconds up to 2^63−1 in a clock
domain you explicitly declare; start must not exceed end. No timestamps are
inferred from filenames or filesystem modification dates. Equal clock IDs
in different groups are not comparable. Same-event frame pairs are never
counted in gap bins. The gap for distinct comparable event intervals is
`max(0,start_a-end_b,start_b-end_a)`. Counts are cumulative and inclusive
at 0, 60, 600, 3600, and 86400 seconds; absent or incompatible clocks have
separate support categories, not zero-valued gaps.

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --review reviewed.csv --clock events.csv --report-locale pt-BR --output runs/timed-support
finder-audit render-metadata-report --run runs/timed-support --report-locale en --output runs/timed-support-en
```

Outputs: `candidate_support.json`, bilingual-capable offline `report.html`
and `run.json`. Only counts, fixed categories and fingerprints are emitted,
not image paths, event keys, notes, photos or timestamps. The original scan
and review are unchanged. The command is bounded to the existing offline
review limit of 5,000 candidate rows, 16 MiB scan/review inputs, and up to
500,000 manifest/clock rows (64 MiB manifest/clock). A search cut short by
its original budget is explicitly incomplete. No result is evidence of
duplicate truth, independence or detector accuracy. See the
[Karoo motivation](../experiments/KAROO_CANDIDATE_REVIEW_RESULTS.md).
