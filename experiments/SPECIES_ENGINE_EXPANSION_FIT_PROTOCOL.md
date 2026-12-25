# Expansion V2 fit protocol — before new training scores

Only original verified visible animal boxes plus newly reviewed boxes. The
expansion review is visibility/box plausibility (nonexpert), not taxonomic gold
standard. All candidate matched blank photos must be reviewed and at the same
location as a retained positive. Drop exact duplicate file or RGB-pixel groups:
any conflicting label drops the full group; otherwise keep the first ordinal
(original precedes expansion). Transitive duplicate groups are joined on either
hash. No validation/test inputs. For the localizer require at least 15 known
images/class overall and ten newly matched camera groups, else do not fit.

Feature encoder: frozen pinned MobileNetV3-Small ImageNet backbone, resize RGB
to 224x224, ImageNet normalization, feature layers 0..8 inclusive (48×14×14).
No finetuning of base. Train on original and horizontal-reflected images (box
edges reflected), no flips selected independently. Normalize each feature
channel by the training-only mean and standard deviation (floor 1e-6).
Shared convolutional head: 48→16 3×3 padded, ReLU, 16→5 1×1. Channel 0 center
objectness logit; remaining channels sigmoid map to subcell offsets and positive
width/height in [1/224,1], clip final edges to image. Positive supervision at
the center cell of each box, all other cells and verified blanks negative.
Balanced BCE (mean positive and mean negative each half), plus SmoothL1 on
decoded normalized cell offsets and sizes at positive cells. No target boxes
for blanks. AdamW (lr .003, weight decay .01), 60 epochs, batch 16, torch seed
42, deterministic CPU, four threads. Use fixed shuffle generator, no early stop
or score-dependent checkpoint selection. Store numeric JSON, not pickle, with
source and review digests. Check round-trip parity and bounded boxes.

Compare train smoke V1 vs V2 descriptively only, report the exact non-overlapping
new data support and in-sample metrics. Full and oracle crop class heads remain
balanced logistic regression on pooled frozen backbone features (C=1, max
1000 iterations, seed 42). Same known images in both arms; no fitting on learned
proposals or external datasets. No calibrated probability, no automatic
identification. A later fresh evaluation must be separately locked.
