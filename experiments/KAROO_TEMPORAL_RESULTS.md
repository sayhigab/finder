# Snapshot Karoo: recorded-time proximity between train and test

This metadata-only diagnostic follows the fixed
[temporal protocol](KAROO_TEMPORAL_PROTOCOL.md). It uses the same pinned
[Snapshot Karoo season 1](https://lila.science/datasets/snapshot-karoo)
data (CDLA-Permissive) and previous assignments. No photos, coordinates,
individual predictions, labels or model were accessed for the temporal
calculation. The locked cohort selection uses its previously declared
labels, but the time diagnostic uses only event IDs, locations, splits and
recorded image times, with no biological label analysis.

All 38,293 metadata image records yielded 14,889 complete source events.
Every event had a parseable nondecreasing recorded datetime sequence and
one declared group. Times have **no UTC offset**. We compare naive seconds
within the same declared location, with an explicitly declared recorded
clock basis (not a verified shared physical camera clock). Camera movement,
drift or resets are not ruled out. The source event labels and file references
were not converted to any frame-level verification.

## Locked image-benchmark cohort (80 events)

The previous 30 train and 50 test events (10 seen, 40 held-out) are unchanged.
Only the five seen location groups contain train/test pairs: all 30 train
and ten seen-test events have comparable support, while the 40 held-out
events have none. Of 60 same-group train/test pairs:

| Gap threshold (inclusive) | Pairs | Distinct train events | Distinct test events | Groups |
|---|---:|---:|---:|---:|
| 0 s | 0 | 0 | 0 | 0 |
| 60 s | 0 | 0 | 0 | 0 |
| 10 min | 2 | 2 | 1 | 1 |
| 1 h | 8 | 8 | 4 | 3 |
| 24 h | 8 | 8 | 4 | 3 |

Four of the ten seen-test events have a recorded-time neighbor in train
within an hour. This helps explain why seen-camera performance should
not be treated as proof of independence. It does not establish the
same individual, duplicate files or the cause of the model's predictions.
The 40 held-out events lack same-group comparability and are not counted
as observations far away in time.

## Full dataset, prior fixed illustrative sequence split

Train/validation/test support: 8,933 / 2,977 / 2,979 events across 15 locations.
All locations cross partitions. For train/test, 3,724,527 pairs are
comparable under the declared recorded-clock basis.

| Gap threshold (inclusive) | Pairs | Distinct train events | Distinct test events | Groups |
|---|---:|---:|---:|---:|
| 0 s | 0 | 0 | 0 | 0 |
| 60 s | 499 | 474 | 408 | 14 |
| 10 min | 12,552 | 5,358 | 2,345 | 15 |
| 1 h | 66,594 | 7,370 | 2,656 | 15 |
| 24 h | 744,662 | 8,460 | 2,917 | 15 |

At 60 seconds, 408/2,979 (13.7%) of test events have a recorded-time
train neighbor; at one hour, 2,656/2,979 (89.2%). A pair count can
include multiple neighbors for one event, so these event counts are
distinct from pair counts. The assignment is illustrative, not an
author-provided model benchmark. No cutoff was tuned and a large
time gap cannot prove independence. No new accuracy measurement was made.

The full location-grouped assignment has 5,118 / 4,208 / 5,563 events,
zero shared groups and zero comparable pairs in all partitions. This is
absence of same-group comparison support, not verified temporal separation.

## Reference and reproduction

An independent blocked NumPy interval-gap calculation explicitly
evaluated all 8,738,590 comparable pairs of the full sequence assignment
and all 60 of the locked cohort. It agreed on every threshold and distinct
event/group count, including zero support in the grouped assignment.
Finder's sorted endpoint algorithm avoids materializing those pairs.
All reports omit raw IDs and times. The source archive and selection
fingerprints are unchanged.

```sh
python experiments/karoo_temporal.py prepare --archive runs/karoo/source.zip --directory runs/karoo/temporal
finder-audit event-temporal --metadata runs/karoo/temporal/locked.csv --output runs/karoo/temporal/locked --report-locale pt-BR
finder-audit event-temporal --metadata runs/karoo/temporal/sequence.csv --output runs/karoo/temporal/sequence --report-locale pt-BR
finder-audit event-temporal --metadata runs/karoo/temporal/location.csv --output runs/karoo/temporal/location --report-locale pt-BR
python experiments/karoo_temporal.py verify --metadata runs/karoo/temporal/locked.csv --report runs/karoo/temporal/locked/event_temporal.json
python experiments/karoo_temporal.py verify --metadata runs/karoo/temporal/sequence.csv --report runs/karoo/temporal/sequence/event_temporal.json
python experiments/karoo_temporal.py verify --metadata runs/karoo/temporal/location.csv --report runs/karoo/temporal/location/event_temporal.json
```

Aggregate reports: [Locked](KAROO_TEMPORAL_LOCKED_METRICS.json),
[Sequence](KAROO_TEMPORAL_SEQUENCE_METRICS.json),
[Location](KAROO_TEMPORAL_LOCATION_METRICS.json).

| Scope | Input CSV SHA-256 | Aggregate JSON SHA-256 |
|---|---|---|
| Locked | `5f0baa82cd8edb581ae19300e327ef39bfe33149c858df36a08ce1488dbe8229` | `c4a1bcc9f4b3347f65cbdac07d774468425d49b25ea994cdf9c0db33cbd3feac` |
| Sequence | `61407101b2b765b5ee00d8f9edc288b5defda5d45ebfc747556db3cd5e9b5c87` | `03e43cbee7de44cb27c9b389e5fdb195007dffe7ac1811a28416f55138479161` |
| Location | `feddd4b6e881f93e9a17ac0fae603ccc5eb83ab3a4bfa3c90e02a5dc0c45a730` | `9ff6e4f5f2ef20295bac956f609787bada6197658a6a093c20ff2e699b0ddf80` |

The normalized source event/timestamp tables stay private. No raw photos,
timestamps, individual identifiers, model or private metadata are distributed.

See the [locked visual candidate follow-up](KAROO_CANDIDATE_REVIEW_RESULTS.md)
for the overlap between the previously unresolved dHash frame pairs and
recorded event intervals.
