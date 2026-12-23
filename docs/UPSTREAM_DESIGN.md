# Design learned from open-source implementations

Finder's developers inspected actual upstream code at the pinned revisions below.
The implementations in Finder are independent, narrow adaptations; the upstream
repositories, code, model weights, and assets are not vendored here. Finder stays
MIT-licensed; each external dependency or dataset retains its own license.
The references identify inspirations, not affiliation or endorsement.

| Upstream | Code examined and license | Finder decision |
|---|---|---|
| imagededup | [hashing.py, PHash and DHash](https://github.com/idealo/imagededup/blob/f0534a6ec10c02379c627696fbd486841068631c/imagededup/methods/hashing.py), Apache-2.0 | Independently implement normalized 2-D low-frequency DCT pHash in NumPy. Retain our split-specific bounded index rather than adopting all-library search/deletion or adding SciPy/PyTorch dependencies. |
| FiftyOne Brain | [duplicates.py](https://github.com/voxel51/fiftyone-brain/blob/2a7a5365d20eb99ca1b8b6ef299f3bcc447472ec/fiftyone/brain/internal/core/duplicates.py), [similarity.py](https://github.com/voxel51/fiftyone-brain/blob/2a7a5365d20eb99ca1b8b6ef299f3bcc447472ec/fiftyone/brain/similarity.py), Apache-2.0 | Rank direct candidate pairs and provide a human review queue. Preserve all primary matches and require explicit decisions; do not adopt greedy removal/chaining as ground truth. Full optional visual integration is a later step. |
| MLflow | [run lifecycle](https://github.com/mlflow/mlflow/blob/317e0b6dd6913a1a8e653b0128477b6b2730d49c/mlflow/tracking/fluent.py#L457-L476), [tracking client](https://github.com/mlflow/mlflow/blob/317e0b6dd6913a1a8e653b0128477b6b2730d49c/mlflow/tracking/client.py), Apache-2.0 | Run-scoped JSON records: explicit RUNNING/FINISHED/FAILED, config/content hashes, source state, versions and artifacts, without mandatory MLflow or remote server. A local-only optional exporter remains future work. |
| WILDS | [iwildcam_dataset.py](https://github.com/p-lambda/wilds/blob/e5ee7bbc267aebe63f7215479b1635cdb9784b80/wilds/datasets/iwildcam_dataset.py#L48-L108), MIT; dataset CDLA-Permissive-1.0 | Preserve all five official ID/OOD splits and location/sequence IDs. Audit metadata locally without downloading images or manufacturing boxes, not an official benchmark score. Actual dataset verification remains pending. |
| Captum | [occlusion.py](https://github.com/meta-pytorch/captum/blob/fce5a926f93ee003f650e4d9e3dca76ae5c363aa/captum/attr/_core/occlusion.py), BSD-3-Clause | Implemented optional multiclass probability mappings and paired fixed-ground-truth-class score drops. Do not interpret changing top-1 confidence as a fixed target score. Future optional window attribution should normalize overlapping occlusions and bound CPU use. |
| VIAME | [CSV reader](https://github.com/VIAME/VIAME/blob/e7a9107012900f415c1f966ef1a2397631768919/plugins/core/read_detected_object_set_viame_csv.cxx), [writer](https://github.com/VIAME/VIAME/blob/e7a9107012900f415c1f966ef1a2397631768919/plugins/core/write_detected_object_set_viame_csv.cxx), BSD-3 core | Plan strict image-key joins, explicit box/label provenance and camera metadata if users need VIAME interchange. Do not infer ground truth or camera identity from detections. No SDK or GPU dependency added. |

## Commands introduced

Use the same virtual environment described in the README. From the repository root:

```bash
python -m finder_audit scan --manifest runs/demo/synthetic/manifest.csv --output runs/scan --near-rank-secondary
```

On Windows, substitute `.\.venv\Scripts\python.exe` for `python` if the virtual
environment is not activated; on Linux/macOS use `.venv/bin/python`.

The `scan.json` records exact overlap counts and near-duplicate candidates.
The `review.csv` is a local queue with the original manifest's one-based
sample ordinals, split names, two distance signals if requested, and editable
`decision` and `notes`. Use only `duplicate`, `distinct`, `uncertain` or
`unreviewed` (blank also unreviewed). Do not remove or edit candidate identity/distance fields.

```bash
python -m finder_audit review --scan runs/scan/scan.json --review runs/scan/review.csv --output runs/review
```

This validates the queue against the original scan and summarizes decisions without
copying notes, declaring their truth, or modifying the dataset. Changing a decision
annotates a direct pair; it does not merge images or imply transitive matches.
To choose pHash as the primary signal, use `--near-method phash`; the default
remains dHash. `--near-rank-secondary` ranks but does not filter primary matches.
When a budget truncates the scan, the ranking covers only found candidates.

Every supported CLI command creates `run.json` with terminal status, config SHA-256,
manifest-file hash, available source Git commit/dirty flag, relevant versions and hashes of
explicit report artifacts. `audit --model-artifact PATH` hashes a file the user specifies;
it does not prove the adapter used it. Manifest hash does not establish image-byte
integrity or training/model provenance. These records are local and not signed.

If you already have [WILDS iWildCam](https://wilds.stanford.edu/datasets/) metadata,
audit it without downloading the photos:

```bash
python -m finder_audit iwildcam --metadata /local/path/metadata.csv --output runs/iwildcam-audit
```

This checks official split names `train`, `val`, `test`, `id_val`, `id_test`,
camera and capture sequence overlap, filename repetition, class coverage and
per-camera support. It has been tested with a synthetic schema fixture only,
not the full approximately 12 GB dataset. Use official annotations for any masks.

## Fixed-target scores (Captum-inspired)

Adapters may optionally return `(label, confidence, class_probabilities)` with the full multiclass probability mapping. The mapping must have finite values in [0,1] summing to one, and the predicted label/confidence must agree with its maximum. Finder reports the change in the **same ground-truth class's** probability from the original to each perturbation, with matched sample support. If probabilities are absent, class sets differ, or the ground-truth class is missing, that pair is not scored. Two-value adapters remain supported. These are diagnostic associations, not causal evidence or calibrated performance guarantees.

## Measured comparison

See [HASH_CHALLENGE.md](../experiments/HASH_CHALLENGE.md). The second signal helps
rank reviewed ambiguous pairs but fails on some crops, so do not adopt an AND
filter by default.
