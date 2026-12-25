# Expansion supplemental matched training cohort

The locked first expansion recovered 191 photos, with 108 visible animals and
17 visible blanks. Only nine camera groups have both, below the ten-group
preregistered detector gate even before exact duplicate filtering. Do not fit
the detector on this cohort alone. The scientific issue is missing matched
negatives, not a classification threshold.

One supplemental acquisition, still training only: within the 25 selected
candidate-blank camera groups, where exactly one of verified animal or verified
blank exists, select up to two additional distinct eligible events of the missing
kind. Missing animals use only the six eligible source species. Use the pinned
metadata and first expansion review/digest, exclude all old gate/pilot and
first-expansion event/image/path identities, one frame per event, fixed SHA
rank with seed `finder-expansion-matched-v2`. Prior matched blank cameras from
the old review cannot enter these newly selected locations. Lock the selection
digest before image retrieval. Review visibility and boxes before any new
predictions, no backfill. Retain at most one verified supplemental blank per
camera after exact dedup, keeping the first valid ordinal. Do not choose images
based on any model score. Require the original ten-group minimum unchanged.
If it still fails, report the remaining shortfall; no detector fit. Full/crop
ranking heads can be fitted independently from supported positive classes,
with all outputs expressly non-accepting. The external cohorts stay untouched.
