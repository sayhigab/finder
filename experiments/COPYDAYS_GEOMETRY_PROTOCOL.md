# Copydays geometry regression

Fixed before running geometric matching on Copydays. The prior [hash
challenge](COPYDAYS_RESULTS.md) motivated this method, so this is explicitly
**regression evidence, not an independent validation** of the new method.

Use the exact same checksum-pinned original and strong archives, full
157-reference/229-query cohort and filename-prefix correspondence as the
[original protocol](COPYDAYS_PROTOCOL.md). Do not select images by previous
success/failure, tune the geometric settings or drop failures. Only local
metadata and aggregate counts will be published.

The new experimental SIFT/homography mode uses 640-pixel maximum image
edge, up to 256 keypoints, reciprocal 0.75 nearest-neighbor ratio, at least
eight spatially unique matches passing RANSAC (3 pixels), at least half the
mutual correspondences inliers and at least 1% of both resized image areas
covered by the inlier hull. The prior global hashes are not a prefilter.
All settings are fixed in code before this regression. No claims of
calibration are made for their numerical values.

Run the actual production candidate search over all 35,953 cross-split
pairs, with 100,000 pair/candidate budgets. Require completion and identical
support; report missing features, all candidates, labelled and other-reference
hits, missed matches, precision and recall, equal-source recall, OpenCV
version and fixed parameters. Compare with the already-published global
hash counts; a union of methods is not an automatic decision rule.
A matched region can be shared scenery, especially with camera traps.
The dataset is not a realistic ecological leakage benchmark, and a future
independent evaluation must be selected before attempting to tune settings.
