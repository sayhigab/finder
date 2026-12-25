# Controlled position audit

A classifier can be sensitive to absolute image position even when the entire visual content is unchanged. This optional command examines that sensitivity on a fixed declared test cohort. The experiment is motivated by [When Where Obscures What](https://arxiv.org/abs/2612.39544), which studies representation correspondence in masked image modeling. Finder instead measures classifier predictions; it does not reproduce that study or establish the same conclusions.

## Inputs and command

Supply a local UTF-8 CSV with `image,label,split,group,sequence`. Paths must be unique files relative to the manifest directory. Splits are `train`, `validation`, or `test`; (group, sequence) identifies a declared event with one consistent label and partition. Existing box columns can be present but are ignored. No bounding boxes, guessed labels, collection or training are required. The manifest must contain every frame of each event you intend to evaluate; Finder cannot prove that frames absent from the manifest do not exist.

For a trusted local ONNX classifier with full class probabilities (or logits converted by the adapter) and the preprocessing/label JSON described in [Local models](LOCAL_MODELS.md):

```sh
finder-audit position-audit --manifest data/manifest.csv --onnx-model classifier.onnx --model-config model.json --canvas 3240 2500 --shift 324 250 --fill 127 --output runs/position
```

Choose canvas width/height and positive horizontal/vertical shifts **before** evaluating. This example accommodates a 2592×2000 source. No clipping, resizing, or rotation is performed when composing the five inputs; each image must fit at all locations. The fixed padding is grayscale, and the default cap is 6,000 model calls (six per test frame, maximum configured cap 60,000). Canvas area is bounded at 16 million pixels. Models may subsequently apply resize, crop or normalization; document and review their actual preprocessing. The trusted Python predictor option must return `(label, confidence, full_class_probabilities)`; the two-value contract is rejected here. Legacy TorchScript and torch.export adapters are supported as in the regular audit.

## What it measures

For every test frame, decode RGB (grayscale is converted to RGB), paste all pixels onto a constant canvas at center, left, right, up and down, then repeat center. Only single-frame JPEG/PNG without transparency or nonidentity EXIF orientation are accepted. The repeat must agree in top prediction and probability to within 1e-6. The same complete class set must be available in every inference. No missing pairs, inference-budget truncation or failed repeat controls are silently dropped.

Each event pools its declared frame probabilities by arithmetic mean; each event counts once. The report compares event accuracy, top-label changes, signed true-label probability change and mean absolute true-label probability change relative to center. Ties are resolved by lexicographic label order. Known/new group scopes refer only to declared training membership and are unavailable without training metadata. These are event labels, not verified frame truth.

`position_audit.json` and the offline bilingual HTML report contain aggregates, not source paths, identifiers or predictions. `run.json` binds the manifest and ordered input bytes and configured model provenance. Use `--report-locale pt-BR` or re-render through `render-metadata-report`. Review small counts before sharing.

A centered padded image is the reference, not the unpadded original. Padding edges and preprocessing may create artificial cues; the audit does not establish that an observed difference is caused by landscape or animal position, that a feature is a shortcut, or that results generalize. A stable prediction does not imply the absence of shortcut learning. No significance threshold or independence claim is made.

## Worked example

The [Karoo comparison](../experiments/KAROO_RESNET_POSITION_RESULTS.md) applies these controls to a raw-pixel classifier and a frozen ResNet50 pipeline. On the same 50 events, ResNet50's accuracy fell from 74% to 68% for right and up shifts, even though composition preserved every source pixel. Its subsequent center crop is an important confound; the comparison describes the two complete pipelines, not intrinsic architectural invariance.

The [whole-frame follow-up](../experiments/KAROO_RESNET_FULL_FRAME_RESULTS.md) removed the center crop while preserving the frozen weights and original fitted head. Sensitivity remained: whole-frame accuracy on unseen cameras fell from 65% at center to 52.5% shifted up or down. Unpadded accuracy also declined with the alternate preprocessing. This fixed-head intervention changes the model input distribution and field of view; it is not an independently trained whole-frame model or a causal estimate of cropping.
