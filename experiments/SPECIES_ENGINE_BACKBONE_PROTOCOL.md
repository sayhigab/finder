# Next development comparison: stronger generic visual representation

The frozen V2 detector improved external Oregon localization only modestly
(10/43 with IoU >= .5) and failed on many scenes. Commons V2 whole-frame
ranked 13/22 known photos correctly, while V2 crop ranked 8/22. Neither
supports automated acceptance. To avoid simply adding data or tuning scores,
compare stronger generic features on the same already-reviewed WCS cohort.

Candidate: [DINOv2-small](https://huggingface.co/facebook/dinov2-small)
([upstream](https://github.com/facebookresearch/dinov2)), Apache-2.0 model
card, safetensors ~88.2 MB, generic pretrained small ViT. Use only pinned
publisher weights/configuration and the installed supported library;
no remote code trust, no third-party model code execution, no pretrained
species-specific head and no weight redistribution. Verify exact revision,
license, file hashes and processor before loading. This is a proposed
experiment, not a claim DINOv2 performs better.

Cohort: the exact 213 reviewed known-species ranker fitting photos nested
within 268 expanded fitting images; pin their media hash sequence. Already
viewed/used for development, never call this independent validation. Use
camera/location group splits, merging exact file/pixel and dHash<=6 linked
groups before assignment; report class support and merged groups. Reproducibly
select five stratified grouped folds with fixed seed 42, no repeat search for
favorable splits; verify all six historical labels in each training fold and
report any unsupported validation class. Run existing bounded complete
geometric verifier across groups as sensitivity diagnostic, reporting
conservative exclusions and whether the same comparison survives. No
source IDs or image rows published; freeze split digest before extracting
features or training heads.

Four matched methods: MobileNetV3-Small whole frame and annotated oracle crop,
DINOv2-small whole frame and annotated oracle crop. Use fixed publisher
normalization/preprocessing and frozen pooled embeddings (DINO CLS token).
Fit StandardScaler + class-balanced logistic regression C=1 solely on each
training fold with deterministic CPU runs; no model selection on validation
folds and no test-time ground truth except the explicit oracle-crop analysis.
The oracle box is not a deployed detector; it estimates the effect of ideal
localization. If preprocessing needs central crop, disclose it and choose
a fixed full-field resize policy before computing any scores. Compare the
same held-out images for all methods: top-1/top-3, pooled per-class and macro
top-1, group counts, paired wins/ties/losses, feature extraction CPU wall
time and peak memory, and actual user-hardware viability separately.
Report weak or inconclusive results without changing the cohort.

A stronger ranker is a development candidate only if it improves macro
top-1 by at least 10 percentage points over its same-view MobileNet baseline
and avoids major per-class regressions (more than one extra wrong image).
No automatic acceptance even if passed; then fit on the full development
cohort and evaluate on a newly sourced, locked, independently reviewed set,
including similar unknown species. Previously examined Orinoquía, Costa Rica,
Oregon, Island Conservation and Commons cohorts cannot be called new external
validation. Next separately develop an auditable open-set rejection method with
group-disjoint known/unknown calibration and independent testing; no threshold
chosen from these already viewed scores.
