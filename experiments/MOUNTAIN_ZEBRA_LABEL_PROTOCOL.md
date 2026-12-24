# Independent Mountain Zebra future-window label support

This follows the negative [Kgalagadi feasibility screen](KGALAGADI_LABEL_SUPPORT_RESULTS.md).
The independent [Snapshot Mountain Zebra source](https://lila.science/datasets/snapshot-mountain-zebra)
reports 71,688 sequences and 73,034 images, with 54 source categories
and about 91% empty images. It is substantially larger than Kgalagadi;
it is selected by published size and independent location, not by observed
split or model results. Annotation reliability is at event level, not
individual frame level. Source license: CDLA Permissive.

Use the official season 1 JSON archive, maximum 20 MB compressed,
64 MiB decompressed; pin archive and JSON hashes before evaluating
coverage. No image bytes, source IDs or locations are published. Require
unique image, annotation and category IDs, valid references, one location
per sequence and complete declared one-based positions. Missing location
or ambiguous identity stops the study. Incomplete positions, conflicting
sequence size, invalid or missing timestamps and decreasing recorded
frame times quarantine the whole event as validation with blank clock
fields. Record each reason; never infer time or complete a sequence from
filenames. Exact source record counts are preflight observations, not
assumed equal to the publisher's available-image count.

Reproduce the Kgalagadi fixed-window assignment: within each location's
recorded naive clock, if at least five valid events, the start time
of the last ceil(20%) is the fixed test boundary, all boundary ties go
to test. Other events in eligible domains are train; smaller domains
and unknown clocks are validation. No timezone or hardware synchronization
is inferred. No labels enter assignment.

Require every frame to have exactly one annotation and unanimous category
IDs for the event. Treat explicit empty/human categories as task-excluded,
not unannotated. Blank labels for missing, conflicting or repeated
annotations and excluded categories. Verify annotation membership if
provided; no label inference. Preserve every event. Categories are source
labels, not necessarily species. Apply the unchanged gaps 0, 60, 600,
3600, 86400 seconds and unchanged label metrics. Independently verify
retained records against all same-domain test starts in memory-bounded
blocks; independently reconstruct support from retained events. If all
clocks or either split are unavailable, report negative preflight only.

Use unchanged pilot feasibility thresholds: at least 5 known test and
10 retained training events per label/domain for both zero and 24h;
at least two distinct labels with the same pair in at least two domains;
at least one removed train event among the pair in those domains.
Report only aggregate feasibility; no model fitting or image downloads.
Should multiple pairs qualify, next experiment must predeclare a selection
rule and controlled sampling before accessing image bytes. Do not change
the threshold if no pair qualifies.
