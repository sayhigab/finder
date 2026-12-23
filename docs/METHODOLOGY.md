# Methodology

The audit operates on a declared manifest and a local model adapter. Use actual training metadata where available; train-set overlap for external pretrained models is generally unknown. Compare test sites using sample supports and class balance.

## Interventions

- Original: unchanged RGB image.
- Foreground masked: replace pixels inside the annotation box with neutral gray.
- Background masked: replace pixels outside the box with gray.
- Random background control: same-sized nonoverlapping patch, selected deterministically. If no valid patch exists, omit the comparison and report its paired sample size.

These are diagnostic perturbations, not causal counterfactuals. A bounding box includes some background and may omit objects; gray pixels are distribution shifts. A score drop alone does not establish reliance on the background. Report paired controls and all results, including null effects and weak baselines.

## Metrics

Accuracy, macro-F1 over labels present in the subset, accuracy drop against paired original predictions and prediction changes. Comparing subsets with different class composition requires care. Wilson intervals are descriptive, not valid independent-sample intervals for serially correlated images. JSON also contains equal-camera-weight accuracy and a deterministic camera-cluster bootstrap percentile interval (2,000 resamples). Intervals are withheld below five cameras; five is a minimum reporting guard, not proof of reliable inference. The statistic describes the sampled camera groups and may still be unstable with few independent clusters.

Split overlap is reported rather than silently removed. Same-camera comparators are intentional in our experiments; holdout groups have no selected training images. Exact decoded-pixel duplicates are not a substitute for perceptual near-duplicate detection.

## Safety and reproducibility

Never publish exact sensitive wildlife locations or raw photos without rights review. Dataset paths must remain inside the manifest directory. Model adapters are executable Python; only use trusted local modules. No uploads or remote inference are performed by Finder itself. Separate data acquisition scripts explicitly fetch public research data.

A release-quality study should predefine its sampling rule, classes, camera splits, model hyperparameters and success criteria; report uncertainty across independent cameras and sequences; reproduce over multiple splits/seeds and distinguish data/model limitations.

## Perceptual candidate scan

With `--near-duplicates`, Finder computes a 64-bit difference hash from an
image resized to 9×8 grayscale pixels and compares fingerprints across declared
splits. `--near-threshold` sets maximum Hamming distance (0–8, default 6).
The index partitions each hash into threshold + 1 blocks; any pair within the
distance threshold must share at least one exact block. A Hamming-distance
check then verifies candidates. This guarantees coverage in fingerprint space
only if the search completes. It does not guarantee detection of every duplicate image.

Candidates have one-based manifest sample ordinals (header excluded), split
names, and distance, not original images or local paths. The default
`--near-max-comparisons 2000000` and `--near-max-matches 1000` cap the search;
the report explicitly records an incomplete scan and the reason when a budget
prevents continuing. The index can require memory proportional to the number of
unique fingerprints. On very large or highly repetitive datasets, measure
resources and partition deliberately; no universal throughput is claimed.

dHash is insensitive to some changes in size/compression but may collide on
different scenes, especially low texture, monochrome night images or fixed
camera backgrounds. Even distance zero does not prove exact duplicate pixels
or leaked samples. Inspect candidate frames and event metadata before deciding
whether to exclude anything. Finder does not remove any samples automatically.

## Additional diagnostic score

When an adapter explicitly returns a complete multiclass probability mapping as its third return value, compare the original and perturbed probabilities of the same ground-truth class, not the changing top-1 confidence. Report mean original-minus-perturbed score and matched support. Rows without matching class mappings are omitted; score sensitivity is not evidence of causality.


## Matched comparison against the same-area control

Fresh audits include a separate `matched_control` object for each aggregate,
camera and class partition. It keeps only rows with original, foreground mask
and same-area nonoverlapping background control predictions, without rerunning
the classifier. Report matched and total image counts, original/foreground/
control accuracy on that exact subset, both accuracy drops, and the contrast
`control_accuracy - foreground_accuracy` (foreground drop minus control drop).
Positive contrast means foreground masking had the larger accuracy decrease;
negative values mean the opposite. Comparisons with zero shared support are
null, not zero. Report a separate true-class score contrast and its paired
support only where all three class mappings are compatible.

The equal-camera contrast averages per-camera mean correctness differences
rather than weighting cameras by their image counts. Its 2,000 group-resampling
percentile interval is descriptive, reproducible at the audit seed, and omitted
for fewer than five supported groups. It does not correct for correlated
events within a camera or establish a causal effect. The full JSON retains
subgroup diagnostics; the offline HTML and MLflow export show aggregate
partitions only. Older saved audits remain unchanged and their reports mark
this newer summary as not recorded.

## Capture-event weighting and hierarchical uncertainty

A declared event is the (camera group, sequence ID) pair, not an independently
verified animal encounter. In recent audits, `event_support` reports original
accuracy and matched foreground-versus-control contrast for each aggregate,
camera and class subset. For either outcome:

1. Compute the mean frame-level correctness (accuracy), or the mean paired
   control correctness minus foreground correctness (contrast), within each
   supported event.
2. Average these event means equally to describe a typical declared event.
3. Also average event means within each camera, then average these camera
   means equally to describe a typical supported camera with event weighting.

Neither statistic is an event-level vote or classifier. A long burst does
not receive a larger weight merely because it contains more frames. The
counts include images, events, cameras, multi-image events, mixed-label
events, maximum frame count, and cameras with only one supported event.
For contrast, a frame must have all three original/foreground/control
predictions; some events may disappear or have fewer supported frames.
Mixed labels and repeated frames deserve inspection rather than automatic
deletion. The original frame-weighted and camera-weighted metrics are unchanged.

The hierarchical percentile interval makes 2,000 draws: sample the number
of supported cameras with replacement, then independently sample the observed
number of supported events within each selected camera instance. Repeated
instances of a camera receive separate event resamples. It is withheld if
fewer than five cameras are supported or if the conservative worst-case
draw count (2,000 × camera count × maximum events in one camera) exceeds
20 million. The JSON states the reason; no partial interval is reported.
Resampling is performed in bounded blocks. The interval is descriptive,
conditional on declared camera/sequence groupings; it does not establish
that events or locations are independent, that frames are independent, or
that a model will generalize. A single event in a camera supplies no
within-camera resampling variation. Do not interpret a narrow interval as
a guarantee when support is limited.

Raw capture sequence IDs are not added to prediction rows. Group/class
summaries remain sensitive as before. The HTML and MLflow show aggregate
partitions; older audits are not modified or retroactively assigned inferred
event support.
