# Roadmap

## Implemented
- Manifest validation, split checks and exact decoded-pixel duplication.
- Paired masks, nonoverlapping area control, per-site and per-class reports.
- Reproducible synthetic experiment and real camera-trap smoke test.
- Local CLI and offline HTML/JSON outputs.

## Next
- Stronger baseline with locked experimental protocol; report null results.
- Improve camera-cluster uncertainty with event-level resampling and support diagnostics. Equal-camera accuracy and a guarded bootstrap interval are implemented.
- Improve perceptual candidate ranking and develop standardized Camtrap DP input.
- Opt-in bounded dHash scan is implemented; validate against labeled duplicate and non-duplicate pairs before claiming precision or recall.
- ONNX model adapter and richer visual evidence.

## Release criteria
- Repeatable results on known disjoint camera groups.
- Documented model/dataset provenance and limitations.
- Automated tests and install instructions verified on supported environments.
- Licenses and private information reviewed before releasing artifacts.
