# Snapshot Karoo: transitive temporal review components

This is a metadata-only follow-up of the [fixed temporal study](KAROO_TEMPORAL_RESULTS.md),
using its exact three input CSV fingerprints and the same recorded-naive
within-location clock assumption. The [component protocol](KAROO_TEMPORAL_COMPONENTS_PROTOCOL.md)
uses all five previously declared gaps, not a cutoff chosen for favorable
results. No images, model or predictions were accessed. No split original
was changed, and no evidence establishes real aligned clocks, causal
shortcut learning, duplicates or independent individuals.

## Full source, illustrative sequence split (14,889 events)

| Gap (seconds) | All components | Largest component (events) | Crossing components | Events in crossing components | Direct cross-split neighbor | Transitive only | Reassignment lower bound |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 14,889 | 1 | 0 | 0 | 0 | 0 | 0 |
| 60 | 12,783 | 53 | 621 | 2,347 | 1,938 | 409 | 983 |
| 600 | 3,520 | 825 | 967 | 11,914 | 11,527 | 387 | 4,772 |
| 3,600 | 1,831 | 1,664 | 557 | 13,376 | 13,262 | 114 | 5,344 |
| 86,400 | 447 | 3,125 | 278 | 14,646 | 14,572 | 74 | 5,826 |

At the already declared 60-second gap, 409 events in crossing components
have no direct near neighbor in another partition. They are reached
through chains that include same-partition links. 983 is the arithmetic
minimum number of records whose current partition could not remain
unchanged if every known component were forced into one existing
partition, ignoring all other constraints. It is not a recommended
split or count of removals. At ten minutes, the largest component
already contains 825 events. This is why changing a gap can have a
substantial cost in support and split flexibility. A declining number
of *crossing components* at greater gaps does not mean fewer affected
events: components merge as the gap grows. All gaps are diagnostic,
rather than an optimized or universally justified threshold.

The full location assignment has precisely the same component counts and
sizes at each gap, but zero crossing components, because the locations
do not cross partitions. That comparison does not prove independent
biological encounters or clock alignment.

## Prior locked image-benchmark cohort (80 events)

| Gap (seconds) | All components | Largest component | Crossing components | Crossing events | Direct cross-split neighbor | Transitive only | Lower bound |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 80 | 1 | 0 | 0 | 0 | 0 | 0 |
| 60 | 78 | 2 | 0 | 0 | 0 | 0 | 0 |
| 600 | 73 | 3 | 1 | 3 | 3 | 0 | 1 |
| 3,600 | 65 | 4 | 4 | 12 | 12 | 0 | 4 |
| 86,400 | 62 | 4 | 4 | 12 | 12 | 0 | 4 |

Five held-out locations do not cross train/test. The crossing components
are within the seen-camera cohort. At 3,600 seconds, 12 events occupy
four crossing components; a lower bound of four events would not retain
their present partition under a forced whole-component strategy. No
event was reassigned or excluded, and no new model score was calculated.

## Independent graph reference

For each of 15 configurations, an independently implemented union-find
graph enumerated interval edges through blocked explicit NumPy gap
calculations. It checked the exact partition of every known event against
the private review ordinals, including every direct/transitive status,
and compared all aggregate counts, split supports and histograms.
Across the repeated thresholds and assignments the reference evaluated
155,976,880 pair distances (not unique pairs across all configurations).
The production sweep does not materialize any graph edges. All source
CSV fingerprints reproduce the prior temporal study exactly. The
15 reports contain no IDs or time bounds. The local private queues
contain row ordinals but are not published.

## Reproduce

Reproduce the three source CSVs using the commands in
[KAROO_TEMPORAL_RESULTS.md](KAROO_TEMPORAL_RESULTS.md). For example:

```sh
finder-audit event-temporal-components --metadata runs/karoo/temporal/sequence.csv --gap-seconds 60 --private-review --output runs/karoo/temporal/components-sequence-60 --report-locale pt-BR
python experiments/karoo_temporal_components.py --metadata runs/karoo/temporal/sequence.csv --run runs/karoo/temporal/components-sequence-60 --gap-seconds 60
```

Repeat for the three assignments and the five fixed gaps. The consolidated
[aggregate results and per-run fingerprints](KAROO_TEMPORAL_COMPONENTS_METRICS.json)
retain every numeric report. The source rows, per-row component identifiers
and private queues remain under ignored local run directories. No original
metadata or model weights are distributed.

[Command guide](../docs/TEMPORAL_COMPONENTS.md) |
[Português](../docs/TEMPORAL_COMPONENTS.pt-BR.md).
