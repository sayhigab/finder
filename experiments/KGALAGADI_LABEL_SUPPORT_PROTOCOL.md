# Kgalagadi: fixed future-window label support (protocol)

This metadata-only follow-up fixes the previously published Kgalagadi
chronology archive, JSON, event plan and gaps (0, 60, 600, 3600, 86400 s)
unchanged; see [chronology results](KGALAGADI_CHRONOLOGY_RESULTS.md).
The plan SHA-256 is e73ef7ec82f79278a6826470c4098b31adf671d932408105cf485007d9d83d44.
No photo bytes or model outputs are accessed; no per-site identities are
published. The source's labels are not independent frame ground truth.

Before looking at label support: reject duplicate image, annotation or
category IDs, dangling image/category references, and disagreement with
the locked event membership. For each event require each constituent
frame to have exactly one annotation and all resulting category IDs to
agree. Distinguish missing annotations, repeated annotations, conflicting
categories and declared non-target categories. Exclude category names
exactly equal to empty or human (case-insensitive); all other consistent
category IDs are treated as source labels, not necessarily species.
Keep every fixed event in the plan, using blank labels for exclusions.
Report exclusion counts; do not infer labels from filenames or nearby
events. No event or label ID is included in published aggregates.

At each gap, measure known/unknown retained train and fixed test event
counts, distinct known train/test labels, known test labels absent from
retained training globally, and known test events without the same label
globally or within the identical declared group and clock domain. Unknown
test labels are counted separately. A same-domain match requires a known
clock; a global match does not establish local comparability. Report
coverage lost relative to the same zero-second retention rule.
Independently evaluate each train record against every comparable test
start and reconstruct the support counts. Do not change assignments,
tune the gaps, or call these counts accuracy.

Feasibility screening for a later prospective pilot (not a training
protocol): consider only distinct consistent source labels, requiring
at least 5 known test and 10 retained training events per label per
domain at both 0 and 86400 seconds; require at least 2 eligible labels,
at least 2 eligible domains supporting the same pair, and at least one
removed event for either label among those domains. Report aggregate
candidate support only; no model fitting or media acquisition this phase.
