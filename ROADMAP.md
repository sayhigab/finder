# Roadmap

## Implemented
- Manifest validation, split checks and exact decoded-pixel duplication.
- Paired masks, nonoverlapping area control, per-site and per-class reports.
- Reproducible synthetic experiment and real camera-trap smoke test.
- Local CLI and offline HTML/JSON outputs.

## Next
- Locked 400-image comparison completed. Frozen MobileNetV3 reached 56% on new cameras, missing the 65% competence target. Plan an independent larger follow-up without tuning on the existing held-out cameras.
- Improve camera-cluster uncertainty with event-level resampling and support diagnostics. Equal-camera accuracy and a guarded bootstrap interval are implemented.
- Extend independently tested pHash/dHash review ranking and human annotation; optional FiftyOne visualization and Camtrap DP input.
- Opt-in bounded dHash scan is implemented; validate against labeled duplicate and non-duplicate pairs before claiming precision or recall.
- ONNX model adapter, optional local MLflow export, real WILDS metadata validation, and richer visual evidence.

## Release criteria
- Repeatable results on known disjoint camera groups.
- Documented model/dataset provenance and limitations.
- Automated tests and install instructions verified on supported environments.
- Licenses and private information reviewed before releasing artifacts.
