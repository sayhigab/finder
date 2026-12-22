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
