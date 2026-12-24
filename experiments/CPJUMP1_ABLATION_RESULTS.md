# CPJUMP1: paired channel replacement numerical check

24 December 2026 UTC. Same fixed sample and **untrained numerical ONNX
fixture** from [ONNX compatibility](CPJUMP1_ONNX_RESULTS.md).
This is neither a new cohort nor a trained biological classifier.

We fixed the full-range tensor contract, raw replacement zero for all
eight ordered channels, unchanged-repeat absolute probability tolerance
1e-6, and maximum 20 inference calls, before running the paired check.
The original predicted fixture class was fixed for every replacement.
Each of the two sites required 10 calls (original, repeat, eight
single-channel variants). No other channel was modified.

| Observation | Result |
|---|---:|
| Paired physical wells / sites | 2 / 2 |
| Model calls | 20 / 20 budget |
| Paired channel changes | 16 |
| Max unchanged-repeat drift | 0 |
| Top-class changes | 0 |
| Unchanged replacement inputs | 0 |
| Max absolute paired-drop error vs independent reference | 0.000000445765 |
| Predetermined reference tolerance | 0.00001 |

Observed mean signed drops, in percentage points of the original
fixture class probability:

| Contract channel index | Mean drop (pp) |
|---|---:|
| 1 | 0.5469 |
| 2 | 0.4614 |
| 3 | 0.6008 |
| 4 | 0.3746 |
| 5 | 0.1638 |
| 6 | 2.1202 |
| 7 | 2.1169 |
| 8 | 2.1177 |

The two selected sites belong to separate validation wells, so site and
well means agree here. All sixteen original-class drops exceed 1e-6.
This tolerance is a numerical repeat control, not statistical significance.
The independent verification decoded TIFFs with tifffile 2026.12.12 and
imagecodecs 2026.11.11, prepared arrays by float64 division and float32
cast, independently replaced one channel, and recomputed the analytical
fixed linear graph and softmax in float64. A separate direct ONNX
Runtime 1.32.0 invocation checked all paired changes, reproduced the
ordered trace fingerprint, and confirmed the aggregate values. Unit
tests also cover top-class flips, negative drops, no-op replacements,
unequal site/well weighting and failure on repeat drift or insufficient budget.

The numbers describe a controlled numerical fixture only. They do not
rank biological channels, establish causal importance, measure accuracy,
or show generalization. Replacing a channel by zero may be out of
distribution even for a trained model. No individual predictions,
raw images, masks or biological labels are exported.

## Repeat

Use the fixed sample, full-range contract and untrained fixture built
in CPJUMP1_ONNX_RESULTS.md, with the same optional dependencies.

```sh
python experiments/cpjump1_ablation.py baseline --output baseline.json
finder-audit microscopy-ablation --metadata runs/tiff-sample/manifest.csv --contract full-range.json --image-root runs/tiff-sample/local --onnx-model runs/numeric-fixture/fixture.onnx --model-config runs/numeric-fixture/config.json --baseline baseline.json --max-inferences 20 --trusted-local-model --output runs/ablation
python experiments/cpjump1_ablation.py verify --sample runs/tiff-sample --contract full-range.json --fixture runs/numeric-fixture --baseline baseline.json --report runs/ablation/microscopy_ablation.json
```

Observed SHA-256 fingerprints (runtime-dependent numerical trace):
- Baseline: c7d4d07343b73556ff886dc6445248b06853ddbccb8e5f4384cd5ebe1c870efc
- Ordered input/ablation: 68e2ea63f1dbfadb5ddb4ef8b740347b5afd381788cf384fe50f4a9f9b69ed1c
- Aggregate JSON: ae8bfd96936e235e8143d667e5798a9626b6eda2393b98c062fb1f3d4e9bbea2
