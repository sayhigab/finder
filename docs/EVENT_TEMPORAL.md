# Audit temporal proximity between event partitions

A camera can record multiple bursts from one visit. Splitting whole
sequences keeps their frames together, but separate sequences from the
same location can still be close in time. This optional metadata-only
audit counts temporal proximity, not confirmed duplicate images or
independent biological encounters.

Create a local UTF-8 CSV with exact columns:

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
e1,camera-a,train,camera-a-clock,100,110
e2,camera-a,test,camera-a-clock,170,175
e3,camera-a,test,other-clock,105,108
e4,camera-b,test,camera-b-clock,105,108
e5,camera-a,test,,,
```

Every event has a globally unique ID, group and one partition
(train, validation, or test). Supply a declared clock basis and
both event bounds in canonical nonnegative integer seconds (0 to
2^63−1); the origin may be any suitable recorded clock origin, but
must be comparable within that specific group/clock pair. No timezone,
camera identity, timestamp or clock offset is inferred. When the basis
or times are unavailable, leave all three clock/time columns blank.
Partial clock declarations, repeated IDs and reversed bounds are
rejected. Limits: 64 MiB and 500,000 rows.

```sh
finder-audit event-temporal --metadata events.csv --output runs/temporal
finder-audit render-metadata-report --run runs/temporal --output runs/temporal-pt --report-locale pt-BR
```

For every unordered pair of partitions, the report counts all same-group
pairs, those with comparable declared clocks, and those not comparable.
For comparable pairs, the gap of two closed intervals is zero when
they overlap or touch; otherwise it is the time from the end of the earlier
interval to the start of the later one. Cumulative thresholds are 0, 60,
600, 3,600 and 86,400 seconds, inclusive. The report also counts distinct
matched events on each side and affected groups, rather than confusing a
pair count with the number of encounters. The example reports three
same-group train/test pairs, only one comparable, and one pair within
60 seconds (at the boundary). The other clock, missing clock and different
group are not treated as distant observations.

The exact bounded calculation uses sorted interval endpoints and binary
search, not enumeration of every pair. A zero pair count with no
comparable support is not proof of temporal separation. Even recorded
same-group proximity is only a review signal: clock drift, resets,
related visits or incomplete event definitions can affect its meaning.
No universal temporal cutoff, statistical independence, leakage
confirmation or accuracy is inferred. The numeric-only local report omits
identifiers and timestamps. Review aggregate data before sharing.

[Actual Snapshot Karoo verification](../experiments/KAROO_TEMPORAL_RESULTS.md).
