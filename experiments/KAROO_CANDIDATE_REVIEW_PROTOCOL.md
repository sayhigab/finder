# Locked Karoo candidate review

This follows the existing [event benchmark](KAROO_EVENT_RESULTS.md); it is
not a new independent cohort or a new evaluation of model performance.
Before reviewing any pair, require the full previously published preflight
to match, independently recheck the source byte and decoded pixel digests,
and recompute all cross-event dHash distances ≤6 on the original RGB images.
Review every candidate, sorted by (distance, first frame ordinal, second
frame ordinal), without filtering by partition, time, or label. The candidate
population is the 33 previously unresolved pairs (20 crossing partitions).
The prior screening for visibly identifiable people applies only if the
original photo fingerprints match exactly.

Prepare private sheets with stable candidate ordinals and two side-by-side
thumbnails, suppressing the bottom 10% in the display only to reduce footer
distraction. The whole-image hashes and original photographs are untouched.
No event identifiers, locations, distances, class labels, partition names or
recorded time differences appear on the sheets. This is limited masking,
not a guarantee of blinding: image appearance and remaining text may still
reveal context. Use the following mutually exclusive visual observations:

- `distinct_visible_content`: clear differences in visible animal pose,
  position, presence or other scene content.
- `shared_background_limited_subject`: similar background dominates while
  no reliable difference in visible subject content can be established.
- `ambiguous`: visible comparison insufficient for either observation.

These are single-reviewer descriptive observations, not identity labels,
duplicate truth, model-correctness judgments or independent annotations.
Freeze a complete ordered private decision list before joining partition and
recorded-time metadata. Compare both frame-pair and unique event-pair support;
retain mixed event-pair observations rather than selecting a majority label.
Use the same recorded-clock assumption and fixed inclusive gaps (0, 60,
600, 3600, 86400 seconds) as the [temporal audit](KAROO_TEMPORAL_RESULTS.md).
Do not infer individuals or camera synchronization, change the benchmark,
choose a new threshold on this sample, or automatically exclude any image.
Publish aggregate counts and cryptographic fingerprints only, not photos,
private sheets, row-level decisions, identifiers, timestamps or coordinates.
