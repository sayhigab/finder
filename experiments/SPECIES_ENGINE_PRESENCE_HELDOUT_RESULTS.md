# Held-out presence challenge: blocked by insufficient independent support

Protocol and 35-pair selection were published before accessing the selected
photos. The original camera-split assignments were preserved. This experiment
assesses the frozen binary presence head, not species identification.

| Stage | Validation | Test | Total |
|---|---:|---:|---:|
| Candidate camera groups with distinct animal and empty events | 21 | 14 | 35 |
| Among them, never sampled in either previous WCS selection | 6 | 4 | 10 |
| Complete pairs accepted at visual review, before duplicate screen | 9 | 8 | 17 |
| Complete pairs after conservative full-frame duplicate screen | 1 | 0 | 1 |

The other 25 selected locations had previously been sampled in an unscored
WCS holdout; all paired events, image IDs and file paths were distinct from
both historical manifests. Of 70 selected images, 69 were retrieved (one
unavailable); the nonexpert pre-score review retained 25 annotated-animal
frames and 26 apparently empty frames. Eighteen were unclear. The original
training review and all 31 matched blank hashes were reconstructed exactly;
the 22 training pairs and their identity hash match the frozen head.

The complete screen covered 4,184 cross-split pairs (44 training and 69
accessible holdout frames): zero exact byte/pixel groups, 28 dHash candidates,
829 SIFT/homography candidates, 834 unique queued pairs. Conservative
exclusion removed 57 holdout endpoints. Candidates are not confirmed
duplicates. Camera footer/time overlays are especially concerning here; this
experiment did not silently override any candidate.

The sole retained validation pair ranked the animal above the blank at all
four fixed cutoffs. This is a single pair, not a performance estimate. With
zero false positives in one independent location, the one-sided 95% exact
upper bound is 95%. No test pair remained and no test prediction was made.
Automatic identification remains blocked. No cutoff was chosen.

See [locked protocol](SPECIES_ENGINE_PRESENCE_HELDOUT_PROTOCOL.md),
[selection](SPECIES_ENGINE_PRESENCE_HELDOUT_SELECTION.json), and
[metrics](SPECIES_ENGINE_PRESENCE_HELDOUT_METRICS.json).

Next: evaluate an untouched dataset from a different source with camera-level
animal/empty matching, and investigate the effect of overlays separately
without changing this experiment's exclusions or reporting a relaxed score.
A high number of geometric candidates alone is not proof of data leakage.

## Separate overlay sensitivity diagnostic (no new predictions)

Applying the same fixed top/bottom 12% geometry exclusions used in the earlier
WCS diagnostic reduced 829 geometric candidates to zero over exactly the
same 4,184 cross-split pairs. Seventeen of 56 annotated boxes intersected
the excluded bands, so this is not evidence that every removed candidate
was false or that those regions are safe to ignore. The original conservative
exclusions and one-pair result remain unchanged. Diagnostic details:
[SPECIES_ENGINE_PRESENCE_HELDOUT_OVERLAY.json](SPECIES_ENGINE_PRESENCE_HELDOUT_OVERLAY.json).
