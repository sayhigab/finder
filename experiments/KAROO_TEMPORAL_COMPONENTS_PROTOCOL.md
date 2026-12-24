# Declared temporal component validation

Use the same three unchanged normalized assignments and source hashes
from [KAROO_TEMPORAL_RESULTS.md](KAROO_TEMPORAL_RESULTS.md): fixed 80-event
image-benchmark cohort, all 14,889 events with sequence assignment, and
all events with location assignment. No images or scores are accessed.
The naive recorded-clock assumption remains exactly the same; no
timezone or real clock identity is inferred. The earlier protocol
already declared five temporal gaps (0, 60, 600, 3600, 86400 seconds).
Use all five without selecting or adjusting a threshold in response to
the new component results. None is a recommended universal cutoff.

For each threshold, connect events in the same declared group and
clock domain when their closed-interval gap is within the threshold.
Group all events connected by any path, including within-split links.
Compare component membership, classless split coverage, the number of
crossing components/events and those with direct cross-split neighbors
versus only transitive links. Count components with some pair beyond the
threshold. The arithmetic lower bound for records not retained in their
current split is the sum over crossing components of component size
minus its largest existing split count. This ignores all class and other
constraints, is not a proposed split and does not justify dropping data.

The explicit independent reference uses a disjoint-set graph, enumerating
all candidate interval edges in blocks of NumPy calculations, regardless
of split. Compare its component partition and direct cross-split flags
against the private review row ordinals. Check all numeric aggregates,
histograms and split counts, including unknown-clock events if present.
No original assignments are changed. The private queue contains no
source identifiers or timestamps, but is linkable by row ordinal; no queue
or original event table is published. All public results are aggregate.
