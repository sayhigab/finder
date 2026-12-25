# Roadmap

Finder is an early research prototype. The status below distinguishes working
features, measured evidence and future work.

## Implemented
- Manifest validation, camera/event split checks and exact decoded-pixel duplication.
- Paired foreground/background masks, nonoverlapping area control and per-site/per-class reports.
- Equal-camera accuracy and guarded camera-cluster bootstrap intervals; matched same-area control contrasts with explicit shared image and score support; event-balanced means and guarded camera/event hierarchical intervals.
- Local CLI and offline HTML/JSON outputs; reproducible synthetic demo. Responsive English/Portuguese report, summary mode and integrity-checked re-rendering without inference.
- Bounded dHash/pHash candidate search, optional dual-signal ranking, model-free dataset scan and manual review CSV with validated decisions. No automatic image removal.
- Experimental bounded local SIFT/homography search without a hash prefilter, with explicitly declared exclusion rectangles, reviewed candidate workflow and optional OpenCV dependency.
- Local run provenance, WILDS iWildCam metadata-only split audit, TDWG 1.0.2/GBIF 1.0 Camtrap DP local metadata preflight and explicit reviewed local-image manifest import; optional paired fixed-ground-truth-class score drops.
- Optional local ONNX, torch.export and legacy TorchScript CPU model adapters, explicit preprocessing and config/model provenance.
- Optional local MLflow export of verified aggregate audit metrics (no source artifacts or per-camera/class details).
- Ten localized READMEs and synthetic benchmark graphics.
- Private offline visual review, ordered image-byte integrity, complete decision CSV export and batch continuation.
- Installable pure-Python wheel/source archive; isolated package smoke workflow on Linux, Windows and macOS (check current CI outcomes).

See [methodology](docs/METHODOLOGY.md) and [upstream design notes](docs/UPSTREAM_DESIGN.md)
for supported behavior and limits.

- Aggregate transitive location/device grouping, component support and supplied-plan crossing diagnostics; no automatic split generation.

- [Local COCO Camera Traps metadata](docs/COCO_CAMTRAP.md), annotation-scope, box geometry and sequence/location split preflight; explicit reviewed local JPEG/PNG subset import with decoded-dimension checks.

- Scope-separated category support by image record, sequence and location; split coverage and explicit frame-index convention diagnostics.

- Bilingual offline metadata HTML for CCT, Camtrap DP and iWildCam with integrity-checked re-rendering.

## Evidence collected
- [Synthetic benchmark](docs/SYNTHETIC_BENCHMARK.md): controlled demonstration of a known background shortcut.
- [Real-image pilot](experiments/REAL_PILOT.md): exploratory results from 120 wildlife photos.
- [Locked evaluation](experiments/LOCKED_RESULTS.md): independent 400-image study; frozen MobileNetV3 reached 56% on new cameras, missing the predeclared 65% competence target. The held-out cohort must not be reused for tuning.
- [Hash challenge](experiments/HASH_CHALLENGE.md): known transformations and a small, selected manual-review subset; this does not establish population precision or recall.
- [Copydays strong-copy challenge](experiments/COPYDAYS_RESULTS.md): 386 external benchmark images; the index agrees with exhaustive search, but the union of fixed hashes returns only 8/229 strongly edited copies. No threshold tuning or population precision claim.
- [Copydays geometry regression](experiments/COPYDAYS_GEOMETRY_RESULTS.md): 167/229 strong copies returned at fixed spatial heuristics; same prior cohort, not independent validation.
- [Independent Wellington geometry challenge](experiments/WELLINGTON_GEOMETRY_RESULTS.md): 48 real camera-trap sources, 192 controlled copies; spatial recall 71.4% vs dHash 28.6%, but 599 other-source candidates and shared camera-footer correspondence in a small review.
- [Wellington footer regression](experiments/WELLINGTON_FOOTER_RESULTS.md): explicit bottom-decile mask retained 47/48 known half-size JPEG copies and removed 495 cross-location other-source candidates, with one missed copy; same motivating cohort.
- [Independent Nkhotakota footer challenge](experiments/MALAWI_FOOTER_RESULTS.md): unchanged bottom-decile mask reduced 1,504 candidates to 53 on 48 separately selected real sources; retained 47/48 controlled copies.
- [Independent SWG study](experiments/SWG_RESULTS.md): 288 real images from 18 location groups. ResNet50 achieved 82.6% held-out accuracy (passing its predefined 65% target), MobileNetV3 84.7%; matched-mask sensitivity differs by model. Bounded duplicate review and pretraining uncertainty remain.
- [Camtrap DP tagged example](experiments/CAMTRAP_DP_EXAMPLE.md): 423 image metadata records, 549 observations, 20 conservative box candidates; no photos accessed.
- [Independent Colombian GBIF publisher package](experiments/GBIF_CAMTRAP_RESULTS.md): 21,396 media records and zero public image candidates; illustrative location-only split still overlaps two device identifiers.
- [Colombian joint-group follow-up](experiments/GBIF_COMPONENTS_RESULTS.md): 20 connected groups; one crosses the illustrative location-only plan, containing 3,452 image records. Independent graph algorithm agrees. No image access.
- [Independent Orinoquía metadata experiment](experiments/ORINOQUIA_RESULTS.md): 112,221 image records, 18,402 sequences, 15,703 crossing sequences in fixed image-ID assignment; no filenames shared and no media accessed.
- [Independent Snapshot Karoo validation](experiments/KAROO_SEQUENCE_RESULTS.md): 38,320 sequence-level annotations collapse to 14,900 category/sequence pairs; 14,889 complete one-based sequences; no images accessed.
- [ENA24 box geometry audit](experiments/ENA24_BOX_RESULTS.md): 65 of 11,596 box annotations exceed declared dimensions; independent decimal check agrees. The missing location/sequence and explicit scope prevent conservative import; no photos accessed.
- [SWG reviewed import compatibility check](experiments/SWG_IMPORT_RESULTS.md): 12 fixed real source photos, eight unsupported MPO files, two ambiguous JPEGs excluded, two original JPEGs successfully imported and independently checked. No model benchmark.
- iWildCam metadata audit has a synthetic schema test, not full real-dataset validation.

- [Karoo fixed-position model comparison](experiments/KAROO_RESNET_POSITION_RESULTS.md): paired 150-frame/50-event diagnostic; frozen ResNet50 pipeline accuracy 74% centered vs 68% right/up, despite intact composition. Raw baseline exactly reproduced; subsequent center cropping confounds interpretation. Reused cohort, not independent validation.
- [Karoo whole-frame position follow-up](experiments/KAROO_RESNET_FULL_FRAME_RESULTS.md): same frozen weights and fixed cropped-feature head, no downstream center crop; unseen-camera centered accuracy 65% vs 52.5% shifted up/down. Unpadded accuracy also declined; altered preprocessing is out of distribution for the fitted head. Descriptive intervention on reused cohort, not an independent trained comparison.

## Next
- Validate real-world event annotations and uncertainty on independent data without tuning the locked Caltech or SWG cohorts.
- Extend overlay validation to mixed layouts, crop/rotation and independent adjudicated pairs, including loss of legitimate region evidence. Evaluate copy-specific representations and manual negative pairs without tuning held-out cohorts. Evaluate camera-trap near-duplicates with reviewed pairs; explore optional FiftyOne visualization and independent validation of Camtrap DP image bindings and optional explicit verified-primary-frame MPO compatibility for CCT. CCT single-frame import now has a small real-media check on the existing SWG cohort.
- Real WILDS metadata validation and richer visual evidence.

## Release criteria
- Repeatable results on known disjoint camera groups.
- Documented model/dataset provenance and limitations.
- Automated tests and install instructions verified on supported environments.
- Licenses and private information reviewed before releasing artifacts.
