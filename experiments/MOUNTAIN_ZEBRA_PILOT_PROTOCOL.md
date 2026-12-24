# Fixed future-window matched-training pilot

The [independent metadata audit](MOUNTAIN_ZEBRA_LABEL_RESULTS.md) established
five feasible label pairs under the earlier criteria. This protocol is
fixed before accessing any selected photo bytes. Reuse the exact pinned
archive, future-window plan and single-label rules. Recompute the candidate
pair screen; require the published five-pair aggregate to match.

Select the qualifying pair with the largest number of eligible fixed
test events, then largest number of eligible domains, then largest number
of train events removed by 24 hours, then lexicographically smallest pair
of opaque source label IDs. Use all its eligible domains. Keep every known
test event of those two labels in those domains. No source class or site
IDs are reported. This is a selected feasibility cohort, not an
independent estimate across arbitrary species or locations.

Balance training by label and domain, using the same number N in each
stratum and both arms: N = min(20, all stratum counts of strictly retained
training beyond 24 hours). N must be at least 10. Order eligible events
by SHA-256 of UTF-8 "mtz-pilot-v1:" plus event ID, then event ID to break
ties. The far-only arm takes the first N beyond 24 hours in each stratum.
The near-exposed arm replaces the last min(N//2, count of removed
strictly-earlier events) of those N by the first that many removed events
in the same stratum. Removed here means margin >0 and <=86400 seconds
relative to the earliest start of **any** fixed test event in the same
group/clock, not just the selected labels. The remainder of the far pool
is shared. Require at least one replacement overall. Preserve the
original test set exactly; test shares no event with either training arm.
Neither arm is the full natural training pool. The comparison isolates
balanced sample size and recorded boundary exposure, not causality or
identical temporal conditions.

Use all original frames of selected complete events; preserve sequence
labels and never claim per-frame truth. Limit to 400 distinct event
frames, 8 MiB per file, 768 MiB total, 40 million decoded pixels per
frame; only public non-human, non-empty, unanimously labeled events
from the pinned source. If any image is inaccessible, invalid, contains
a recognizable person on review, or exact decoded pixels repeat across
distinct events, stop and report; never replace an inconvenient example.
Read only permitted image paths beneath the publisher's public Mountain
Zebra prefix. Record ordered byte and decoded-pixel fingerprints, count
cross-event dHash distance <=6 candidates and crossing train/test pairs
separately for each arm. Private review of event thumbnails and all such
cross-train/test candidates before any training; no automatic declaration
of duplicates from hashes. If unresolved potential duplicates remain,
do not fit a model. No raw pixels, event IDs, labels, locations or
private paths are published.

If eligible after preflight, evaluate fixed raw RGB 48x48 baseline and
ImageNet ResNet50 IMAGENET1K_V2 2048-dimensional pooled features, same
preprocessing for both arms, mean frame features per whole event.
StandardScaler and logistic regression C=1, max_iter=2000, random_state=42,
fit only the selected training events for each arm. Do not tune or select
a model using test performance. Report test pooled accuracy, macro
accuracy averaged over label/domain strata, paired correctness counts
and difference between arms, separately by representation. With only
two selected domains, no generalization claim, no significance claims
or causal interpretation; pretraining overlap and repeated individual
animals are unknown. Equal event count does not imply equal animals.
