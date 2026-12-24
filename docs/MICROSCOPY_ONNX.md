# Local multichannel ONNX compatibility check

[Português brasileiro](MICROSCOPY_ONNX.pt-BR.md)

Prepare a [TIFF manifest and tensor contract](MICROSCOPY_TENSORS.md) that
match the actual trained model. From the repository, install the optional
microscopy ONNX dependencies:

```sh
python -m pip install ".[microscopy-onnx]"
```

Declare the exact SHA-256 of the tensor contract and the model's output
label order and semantics. Obtain the hash of contract.json with Python
(on Windows, Linux or macOS):

```sh
python -c "import hashlib,pathlib;print(hashlib.sha256(pathlib.Path('contract.json').read_bytes()).hexdigest())"
```

Example model-config.json (replace the illustrative fingerprint and label
names with the actual ones):

```json
{
  "schema_version": 1,
  "tensor_contract_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "labels": ["class-a", "class-b"],
  "output": "logits"
}
```

Output must be either logits (converted by stable softmax) or already
normalized probabilities. Specify 2–4,096 unique labels in the model's
actual output order. The fingerprint checks exact contract bytes, not
whether training truly used the declared channel order and scaling.

```sh
finder-audit microscopy-onnx --metadata selected.csv --contract contract.json --image-root local-images --onnx-model model.onnx --model-config model-config.json --trusted-local-model --output runs/onnx-audit
finder-audit render-metadata-report --run runs/onnx-audit --output runs/onnx-audit-pt --report-locale pt-BR
```

Only explicitly trusted, regular local, self-contained ONNX files are
accepted. The parser rejects external tensor data before opening the
ONNX Runtime session. The runtime is CPU-only, single-threaded and its
telemetry-disable API is invoked. This is not a sandbox for malicious
models; do not load untrusted graphs. No model is downloaded. Model size
is limited to 256 MiB, config to 64 KiB, and each run to 512 sites plus
the existing TIFF and tensor budgets.

A model must have exactly one float32 NCHW input and one floating output
shaped [1, number of labels]. Fixed dimensions must match the declared
contract, and actual input/output are checked at inference even when the
graph dimensions are symbolic. The audit rejects nonfinite values and
invalid probability distributions. The adapter does not resize, convert
RGB, infer labels or transform inputs beyond the explicit tensor contract.

Reports contain counts of valid site distributions, distinct predicted
classes and exact top-score ties, split counts and aggregate provenance.
They do not include raw identifiers, per-site scores, individual class
names or image arrays. The ordered input/prediction fingerprint records
this execution and may differ across runtime versions. **No ground-truth
labels are supplied, so no accuracy, calibration, biological validity
or generalization is measured.** Class diversity is a compatibility
diagnostic only.

The optional [fixed numerical fixture](../experiments/CPJUMP1_ONNX_RESULTS.md)
shows a comparison against an independent decoder and reference computation;
it is deliberately untrained.

For paired channel sensitivity with a fixed target and explicit baseline,
see [channel replacement audit](MICROSCOPY_ABLATION.md).
