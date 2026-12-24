# Paired microscopy channel replacement

[Português brasileiro](MICROSCOPY_ABLATION.pt-BR.md)

After the [trusted local ONNX compatibility check](MICROSCOPY_ONNX.md),
use channel replacement to examine sensitivity to a **declared constant
baseline**. This is not causal attribution, model accuracy or a
biological importance score. Replacing a whole channel can take a
sample outside the model's training distribution.

Prepare a baseline.json for the exact tensor input contract. Example
for a two-channel contract (replace the illustrative hash and IDs with
the actual ones):

```json
{
  "schema_version": 1,
  "tensor_contract_sha256": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
  "repeat_abs_tolerance": 0.000001,
  "channels": [
    {"channel_id": "DNA", "raw_value": 0},
    {"channel_id": "RNA", "raw_value": 256}
  ]
}
```

Use the exact contract's SHA-256 and ordered channel IDs. Each baseline
is an integer in the channel's unsigned range (0–255 or 0–65535), in
raw units before the declared tensor scaling. All values are explicit;
there is no inferred mean or background, and zero does not mean
biologically neutral. The repeat tolerance is an absolute probability
difference between 0 and 0.001.

```sh
finder-audit microscopy-ablation --metadata selected.csv --contract contract.json --image-root local-images --onnx-model model.onnx --model-config model-config.json --baseline baseline.json --max-inferences 4096 --trusted-local-model --output runs/ablation
finder-audit render-metadata-report --run runs/ablation --output runs/ablation-pt --report-locale pt-BR
```

For each selected site the audit:

1. Runs the original model and fixes its original top predicted class
   for all variants (ties use the declared output class order).
2. Repeats the **unchanged** input. If any probability differs beyond
   the stated tolerance, or the top class changes, the run fails.
3. Replaces exactly one channel at a time by its explicit constant,
   using the same declared scaling; other channels remain unchanged.
   Each variant starts from the original values. A replacement that
   leaves the input unchanged must also pass the repeat check.
4. Measures the original target probability minus the variant target
   probability. Positive means a drop; negative means a gain, even if
   the variant's top class changes.

The budget is determined before loading the model: C + 2 calls per site,
where C is the contract channel count. Every channel is evaluated,
including no-op replacements. Default maximum 4,096 calls, user-adjustable
up to 20,000; at most 512 sites plus existing tensor and model limits.
A run that does not fit the full budget fails rather than silently
dropping sites or channels.

The aggregate report includes per-channel index in the contract (1-based),
raw baseline, paired sites and physical wells, signed mean site drop,
signed well-balanced mean drop (each well's site average weighted once),
mean absolute site change, counts of drops/gains beyond repeat tolerance,
top-class changes, and unchanged inputs. HTML shows probability changes
in percentage points (pp); JSON stores fractions. Empty splits have
no mean, not zero. The tolerance is a numerical repeat control, not a
statistical significance threshold. Site and well means are descriptive;
they do not establish independent biological replicates. No raw IDs,
image arrays, individual scores or class names are exported.

[Fixed untrained fixture verification on real CPJUMP1 TIFFs](../experiments/CPJUMP1_ABLATION_RESULTS.md).
