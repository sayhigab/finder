# Audit an ONNX, torch.export or TorchScript classifier

[Português brasileiro](LOCAL_MODELS.pt-BR.md)

Finder can now run a **trusted local model file** on CPU without writing a Python
adapter. These optional integrations support an RGB image classifier with a
single input and one multiclass floating-point output, shape `[1, number_of_classes]`.
No model weights are downloaded by the adapter and no image data is sent to a service.

## 1. Try the complete workflow

Run the commands from the repository root with Python 3.10+ and a virtual
environment, as described in the [README](../README.md). Replace `python` below
with `.\.venv\Scripts\python.exe` (Windows PowerShell) or `.venv/bin/python`
(macOS/Linux) if not using an activated environment.

### ONNX (recommended for a portable exported model)

```bash
python -m pip install -e ".[onnx]" onnx
python examples/local_model_demo.py --backend onnx --output runs/onnx-fixture
python -m finder_audit audit --manifest runs/onnx-fixture/manifest.csv --onnx-model runs/onnx-fixture/classifier.onnx --model-config runs/onnx-fixture/model.json --output runs/onnx-audit
```

### torch.export (recommended for current PyTorch)

```bash
python -m pip install -e ".[torch-export]"
python examples/local_model_demo.py --backend torch_export --output runs/pt2-fixture
python -m finder_audit audit --manifest runs/pt2-fixture/manifest.csv --torch-export-model runs/pt2-fixture/classifier.pt2 --model-config runs/pt2-fixture/model.json --output runs/pt2-audit
```

### TorchScript (legacy, only PyTorch versions before 2.16)

PyTorch [removed the public TorchScript APIs in 2.16](https://docs.pytorch.org/tutorials/intermediate/torch_compile_tutorial).
Use a separate environment for the legacy `torch` extra, or prefer ONNX or `torch.export`.

```bash
python -m pip install -e ".[torch]"
python examples/local_model_demo.py --backend torchscript --output runs/torch-fixture
python -m finder_audit audit --manifest runs/torch-fixture/manifest.csv --torchscript-model runs/torch-fixture/classifier.pt --model-config runs/torch-fixture/model.json --output runs/torch-audit
```

Open `runs/onnx-audit/report.html` or `runs/torch-audit/report.html`, or `runs/pt2-audit/report.html`. The examples
create a tiny red/blue classifier, two synthetic images and the config. Expect
two test samples, 100% original accuracy and a positive mean fixed true-class
score drop under foreground masking. This only checks the adapter path, not
wildlife classification, training quality or camera generalization. Use fresh
output folder names on repeat runs.

## 2. Audit your own model

Keep your model file, dataset and config on your computer. Prepare a CSV
manifest as in the README. Labels must match your exported model's classes.
Create a JSON file, for example:

```json
{
  "labels": ["opossum", "raccoon"],
  "image_size": [224, 224],
  "mean": [0.485, 0.456, 0.406],
  "std": [0.229, 0.224, 0.225],
  "output": "logits"
}
```

**Change every field to the real export's contract.** Label order is the actual
output index order, image size is `[height, width]`, mean and standard deviation
are RGB values in [0,1] scale, and output is either `logits` (softmax applied) or
`probabilities` (validated and not softmaxed again). The fixed preprocessing
is RGB conversion, bilinear stretch to the specified dimensions, division by
255, channel normalization, float32 NCHW with batch size 1. Use a trusted
`--predictor module:function` instead for center crops, letterboxing, a different
layout, quantized inputs, detection or multi-label sigmoid models.

```bash
python -m finder_audit audit --manifest data/manifest.csv --onnx-model data/classifier.onnx --model-config data/model.json --output runs/my-model
```

For a CPU `torch.export` model, replace the ONNX flag with
`--torch-export-model data/classifier.pt2`. Export with `torch.export.export`
and `torch.export.save` using the model in evaluation mode and a matching input
shape. Exported programs may not be compatible across different PyTorch
versions; use the version used to create the export. For legacy TorchScript,
use `--torchscript-model data/classifier.pt`. A state dict,
ordinary Python pickle, Hugging Face repository or raw checkpoint is not accepted
as a TorchScript module. Never load a model artifact or Python adapter from an
untrusted source; serialized models can contain executable or resource-intensive
operations. CPU-only execution is not a security sandbox.

## 3. Inspect the results

- `report.html`: original and perturbed accuracy and fixed-ground-truth-class score drops.
- `audit.json`: detailed predictions, including all output class probabilities.
- `run.json`: model file and configuration SHA-256, adapter source SHA-256, package
  versions and output checksums. This covers the provided single artifact, not
  external ONNX weight files, training provenance or input correctness.

Check that the original predictions match a separate trusted inference script
before interpreting the masked results. Wrong labels, normalization or
preprocessing can invalidate an entire audit. An adapter's confidence is not
automatically a calibrated probability; mask results are diagnostics, not causal
proof. Anonymize sensitive camera identifiers and labels before export.
