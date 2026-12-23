# Experimental local image geometry scan

[Português brasileiro](GEOMETRY.pt-BR.md)

The hash detector is inexpensive but missed heavily edited copies in the
[Copydays study](../experiments/COPYDAYS_RESULTS.md). Finder provides a
separate, optional spatial correspondence scan. It does not rely on hash
candidates, does not load a learned model and does not access the network.

The [Copydays geometry regression](../experiments/COPYDAYS_GEOMETRY_RESULTS.md) returned 167/229 labelled strong copies, compared with 8/229 for the hash union on the same previously studied cohort. It is not independent validation or a camera-trap precision estimate.

[Independent Wellington wildlife challenge](../experiments/WELLINGTON_GEOMETRY_RESULTS.md): geometry returned 137/192 known transformed copies versus 55/192 for dHash, but also returned 599 other-source candidates. Shared camera footers were a measured confounder in a small provisional review; never treat a candidate as a confirmed duplicate.

## Install and use

From an existing Finder checkout (in the activated virtual environment):

```sh
python -m pip install -e ".[geometry]"
finder-audit scan-geometry --manifest runs/my-dataset/manifest.csv --output runs/geometry
```

The usual Finder manifest is required, with valid image boxes; the boxes
are not used to choose which regions are compared. Images must reside
locally. The command uses the same split-integrity checks as `scan`.
It writes `scan.json`, `review.csv` and `run.json`. As with the standard
scan, sample ordinals refer to one-based manifest rows excluding the header.
No raw keypoints, descriptors, transformation matrices, images or paths
are written to the candidate queue. Group identifiers in split checks can
still be sensitive: keep outputs private.

The default compares at most 10,000 cross-split pairs and returns at most
1,000 candidates. Use the flags to raise limits explicitly:

```sh
finder-audit scan-geometry --manifest runs/my-dataset/manifest.csv --max-pairs 100000 --max-matches 10000 --output runs/geometry-larger
```

The scan supports at most 2,000 images, 40 million pixels per image before
resizing, 100,000 pairs and 100,000 candidates. Both budgets are positive
integers. The result exposes total/processed cross-split pairs, featureless
pairs, number of images without descriptors, completion and stop reason.
A budget hit returns a partial result, not proof that the remaining pairs
are distinct. No spatial match is required for exact-pixel duplicate flags.

## Review

Fill in the `decision` column with `duplicate`, `distinct`, `uncertain`
or `unreviewed`. Keep all rows and candidate fields unchanged. Then run:

```sh
finder-audit review --scan runs/geometry/scan.json --review runs/geometry/review.csv --output runs/geometry-review
```

The review validates every candidate identity and measurement against the
original scan and never edits or deletes images.

## Method and limitations

The optional OpenCV implementation extracts up to 256 SIFT keypoints per
grayscale image after limiting the long edge to 640 pixels. Raw image
orientation is used, as with the Finder hash scan. Reciprocal L2
nearest-neighbor ratio matches (0.75) must correspond to spatially unique
points. A RANSAC homography with a 3-pixel reprojection threshold needs
at least eight inliers, at least half of the reciprocal correspondences,
and an inlier convex hull covering at least 1% of each resized image area.
Candidate ranking prioritizes number of inliers and inlier fraction,
not a calibrated probability of duplication. The thresholds are heuristic,
not tuned to a wildlife corpus.

The method looks for shared planar image regions. In a static camera trap,
different wildlife observations may share a convincing background geometry;
repeating structures can also mislead. Very small, textureless, severely
modified or non-planar regions may fail. This is a manual-review aid and
not confirmation of duplicate content or absence of leakage. CPU costs
include feature extraction plus cross-split pair matching; use bounded
subsets only with clear scope. Results may differ across OpenCV versions.

Sources: [Lowe (2004), scale-invariant image features](https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf);
[OpenCV homography documentation](https://docs.opencv.org/4.x/d1/de0/tutorial_py_feature_homography.html).
The implementation is independent and uses OpenCV's public APIs.
