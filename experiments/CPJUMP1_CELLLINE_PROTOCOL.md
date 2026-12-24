# Locked pilot: cell-line labels across CPJUMP1 plates

This is a new, deliberately small **trained baseline**, not a benchmark of
biological mechanisms or a clinical classifier. The question is whether Finder can
audit a genuinely fitted microscopy classifier on plates withheld from fitting.
The previous numerical fixtures were untrained. Cell-DINO's Cell Painting
backbone and DeepProfiler's pretrained CNN produce embeddings, not the two
class probabilities needed here; Cell-DINO also has separate noncommercial
research terms. We will not download or redistribute those weights.

## Selection before image access

Use the pinned CPJUMP1 metadata and hashes in
[the well-level study](CPJUMP1_WELLS_RESULTS.md), with the authors'
[code and data documentation](https://github.com/jump-cellpainting/2024_Chandrasekaran_NatureMethods_CPJUMP1/tree/56845c7d4dc322652952783d91dae0ffef47829f).
Image objects are publicly licensed CC0 in the
[Cell Painting Gallery](https://registry.opendata.aws/cellpainting-gallery/).
Select exactly the eight plates with explicit A549 or U2OS labels, known single
batch `2020_11_04_CPJUMP1`, Compound modality, and 24-hour timepoint.
Within each class, sort plate barcodes lexicographically; first two train,
last two test. For every plate take the four fixed shared well positions
B03, F09, K16, O22, site 01, channel IDs 2 and 5 (Alexa568 and Hoechst33342,
respectively, per the source description). Require one acquisition directory
in the primary batch and one exact matching TIFF per slot. No replacements
or post-hoc exclusions. The pilot therefore has 8 plates, 32 wells/sites,
64 images, 16 train and 16 test sites, balanced classes in each.
Prior work inspected different wells on one plate; this is not an independent
replication of the dataset. Neither plate identities nor labels are inferred
from pixels. Labels refer to documented cell lines only.

Record source object list, byte hashes, split and tensor contract locally before
decoding. Limit objects to 8 MiB each, total 384 MiB, 1080×1080 uint16 single
page TIFFs. Abort on missing/ambiguous slots, different geometry, cross-split
exact decoded duplicate, or budget discrepancy; do not substitute images.
Use contract NCHW float32, full-range scaling, ordered channels 2, 5.

## Locked fitting and evaluation

Use the two spatial channel means as the only features, calculated in float64
from the exact scaled float32 pixels. Fit StandardScaler on the 16 train
sites only; train binary scikit-learn LogisticRegression(C=1, solver=lbfgs,
max_iter=1000, tol=1e-8) with its default intercept; labels A549=0, U2OS=1.
Abort if a feature has zero train variance or the optimizer does not converge.
Export equivalent ONNX with float64 mean and linear operation, float32
two logits [0, binary logit], no learned preprocessing from test images.
Run Finder microscopy-onnx and microscopy-ablation on all fixed sites, with
zero raw baselines and repeat tolerance 1e-6. Compare every probability from
ONNX to NumPy/scikit-learn reference (absolute tolerance 1e-5); aggregate
accuracy per split and class confusion, and mean accuracy across plates.
For ablation compare every original-class probability difference against
independent analytic means (absolute tolerance 1e-5), not a switch to a new
target class. Report both gains and drops, no-ops, and flips. Publish only
aggregate metrics, provenance and code, not images, raw per-site features or
predictions. If the accuracy is poor, report it unchanged; no performance
threshold is required for the software audit.

The train/test partition is independent by physical plate, not by study,
laboratory, imaging batch, modality, timepoint, or biological perturbation.
Cell line is constant per plate; morphology, illumination, staining and
plate-associated acquisition differences may all predict labels. Spatial
means omit cellular structure; neither performance nor zero-channel
ablation establishes biological identity or causal importance. Zeroing is
an out-of-distribution intervention. Equal plate sizes here do not create
independent within-plate samples. A larger separately locked replication
would be necessary for any scientific performance claim.

References: [Cell-DINO](https://github.com/facebookresearch/dinov2/blob/main/docs/README_CELL_DINO.md),
[DeepProfiler](https://github.com/cytomining/DeepProfiler),
[CPJUMP1 source paper](https://doi.org/10.1038/s41592-024-02241-6).
