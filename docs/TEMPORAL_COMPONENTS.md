# Group temporal review candidates without changing a split

The [temporal proximity audit](EVENT_TEMPORAL.md) counts event pairs. This
command turns a **user-chosen inclusive gap** into transitive connected
components, preserving every original partition. It is useful for reviewing
possible dependence among recorded visits or deciding whether a future split
must retain a whole temporal component.

Use the same exact CSV contract as the temporal audit:

```csv
event_id,group,split,clock_id,start_seconds,end_seconds
a,camera-a,train,clock-a,0,0
b,camera-a,train,clock-a,60,60
c,camera-a,test,clock-a,120,120
d,camera-a,test,,,
```

```sh
finder-audit event-temporal-components --metadata events.csv --gap-seconds 60 --output runs/temporal-components
finder-audit render-metadata-report --run runs/temporal-components --output runs/temporal-components-pt --report-locale pt-BR
```

There is no default gap and no universally valid value. Only intervals in
the same declared group and clock domain can be connected; unknown clocks
remain ungrouped rather than assumed independent. For the example, the
three timed events form one crossing component, even though a and c are
120 seconds apart. b and c have a direct cross-partition neighbor; a is
linked to the test partition only through b. The fourth event has unknown
time and is not a singleton component. Sorted interval endpoints and a
running maximum end find the exact components without materializing
an edge list.

The aggregate report counts crossing components, every event within them,
direct cross-split neighbors, transitive-only events, and components whose
members include a pair farther apart than the threshold. It also reports
an arithmetic lower bound: for each known component, size minus the
largest existing partition count. This is the minimum number of events
that would not remain in their current partition if the whole component
were assigned to one existing split, ignoring class/time constraints and
unknown clocks. It is **not** a proposed reassignment or deletion.

To inspect which rows were flagged, explicitly request a **private** queue:

```sh
finder-audit event-temporal-components --metadata events.csv --gap-seconds 60 --private-review --output runs/private-temporal-review
```

The private CSV contains one input *data-row ordinal* (1-based, excluding
header), component number within the run (blank if unknown clock), existing
split and review status. It is linkable to the exact hashed metadata CSV;
do not share it with that source. Status is `cross_partition_direct`,
`cross_partition_transitive`, `one_partition_component` or `clock_unknown`.
No new assignment is made, input bytes remain unchanged, and the default
report does not contain the row queue. Re-rendering uses only completed
aggregate JSON, not the original table or private queue.

[Snapshot Karoo component validation](../experiments/KAROO_TEMPORAL_COMPONENTS_RESULTS.md).
