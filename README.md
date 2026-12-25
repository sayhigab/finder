<div align="center">
  <img src="docs/assets/finder.svg" alt="Finder: a magnifying lens over a camera trap frame" width="240" />
  <h1>Finder</h1>
  <p><strong>English</strong> · <a href="README.pt-BR.md">Português (BR)</a> · <a href="README.es.md">Español</a> · <a href="README.fr.md">Français</a> · <a href="README.zh-CN.md">简体中文</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.tr.md">Türkçe</a> · <a href="README.ru.md">Русский</a> · <a href="README.uk.md">Українська</a></p>
  <p><strong>Is your image classifier learning the right things?</strong></p>
  <p>Finder audits image classifiers and their datasets. It runs locally, with reproducible checks for shortcut learning and data leakage.</p>
  <a href="LICENSE">MIT license</a> · <a href="docs/METHODOLOGY.md">Methodology</a> · <a href="experiments/REAL_PILOT.md">Real-world pilot</a> · <a href="CONTRIBUTING.md">Contribute</a>
</div>

> **Research prototype.** Finder measures sensitivity to controlled image changes and checks declared dataset splits. It does not certify a classifier, prove causality, or establish that a pretrained model has never seen a test image.

## Why Finder?

A model trained to identify animals might recognize the background rather than the animal. Its accuracy can fall when the camera moves to a new location. Finder checks the dataset for overlap, masks regions of the same image to compare predictions, and measures performance by camera group. The results are available in an offline report. Finder is an audit tool, not a species-identification model.

![Observed accuracy in the controlled synthetic benchmark and real-image pilot](docs/assets/benchmark.svg)

The synthetic experiment intentionally reverses background correlation on held-out cameras. The whole-image model drops from 100% to 0%; a controlled foreground-only baseline stays at 100%. The small Caltech pilot confirms that the audit runs on wildlife photographs, but its first classifier reaches only 50% on new cameras. Neither result is a claim of real-world model efficacy. Two exploratory feature baselines also showed gaps on the same small reused split: see the pilot notes for all results.

**Study with 400 images:** the [locked downstream evaluation](experiments/LOCKED_RESULTS.md) measured 78% accuracy on familiar cameras and 56% on new cameras for frozen MobileNetV3, below the predeclared 65% held-out target. The raw-pixel baseline reached 72% and 56.5%. This negative result is fully reported; it does not establish causal shortcut learning or real-world efficacy.

**Independent SWG study (288 images, 18 location groups):** [locked results](experiments/SWG_RESULTS.md) reached 82.6% held-out accuracy with frozen ResNet50 and 84.7% with MobileNetV3. The foreground response differed by model; these are descriptive, not causal, results.

## Test Finder for yourself

You do not need wildlife photos, a trained model or an API key for the first test. The demo generates 360 synthetic images, trains two small classifiers on 200 and evaluates them on 160. You need Python 3.10+, Git and internet for dependency installation. No GPU needed.

[Install without Git or a repository checkout](docs/INSTALL.md) if you only want to run Finder.

1. Open a terminal (PowerShell on Windows; Terminal on Linux/macOS). Copy the block for your operating system, one line at a time. These commands install Finder in an isolated Python environment and run the benchmark. If git or python is not recognized, install Git and Python from their [official](https://git-scm.com/downloads) [websites](https://www.python.org/downloads/), then reopen the terminal. If the finder folder already exists, skip the git clone line and enter that folder.

### 2. Windows (PowerShell)

```powershell
git clone https://github.com/sayhigab/finder.git
cd finder
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[demo]"
.\.venv\Scripts\python.exe -m finder_audit demo --output runs/demo
```

### 2. Linux/macOS

```bash
git clone https://github.com/sayhigab/finder.git
cd finder
python3 -m venv .venv
.venv/bin/python -m pip install -e ".[demo]"
.venv/bin/python -m finder_audit demo --output runs/demo
```

### 3. Open your report

When the terminal prints `Report:`, open `runs/demo/report.html` in your browser. From the finder folder use the command below for Windows, or open the file from your file manager on Linux/macOS. `audit.json` contains the paired predictions in machine-readable form. To repeat the demo, choose a new output folder such as runs/demo-2.

```powershell
Start-Process .\runs\demo\report.html
```

### 4. Understand what you see

The model seeing the complete image achieves 100% on familiar cameras but 0% on new ones in this deliberately biased synthetic benchmark. The foreground-controlled model stays at 100% for both. Look at the original and masked input rows, sample count, accuracy drop, and label changes. The demo checks a known artificial shortcut; this is not real-world performance. The [real-image pilot](experiments/REAL_PILOT.md) is a separate experiment.

### 5. Try the audit with a working example

After the demo, the included example adapter can audit its generated manifest using a simple shape rule. It is only a demonstration, not a trained or calibrated model. Run the block for your operating system, then open runs/demo-custom/report.html. Use a new output folder on repeated runs.

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest runs/demo/synthetic/manifest.csv --predictor finder_audit.demo_adapter:predict --output runs/demo-custom --near-duplicates
```

## Audit your own model (advanced)

[Audit a local ONNX / torch.export or TorchScript model](docs/LOCAL_MODELS.md) — no custom Python adapter required.

[Compare experiments in local MLflow](docs/MLFLOW.md).

[Read, translate or summarize the offline HTML report](docs/REPORT.md).

Create a UTF-8 CSV with paths relative to the manifest.

```csv
image,label,split,group,sequence,x0,y0,x1,y1
images/frame.png,deer,test,camera-42,event-1,20,15,100,80
```

Each row represents a single labeled image and one bounding box (pixel coordinates, exclusive upper bound). Groups represent camera locations; sequences identify declared capture events; they do not establish statistical independence. For other model formats or preprocessing, use a **trusted** local, importable Python adapter returning label and confidence.

The example below is the adapter contract, not a standalone model. Replace the placeholder with inference for your actual trained model; the adapter must be importable and trusted.

```python
def predict(image):
    # Run your own model on a PIL RGB image; return its predicted label and score.
    ...
```

**Windows (PowerShell)**

```powershell
.\.venv\Scripts\python.exe -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

**Linux/macOS**

```bash
.venv/bin/python -m finder_audit audit --manifest data/manifest.csv --predictor my_adapter:predict --output runs/my-audit
```

Finder reports group and sequence overlap, exact decoded-pixel duplicates, per-group/class metrics, equal-camera accuracy and guarded camera bootstrap summaries, paired label changes, accuracy with foreground/background masked, and same-area background controls when feasible. It does not copy original images or local file paths into reports. Group names and class labels can still be sensitive.

Optional: add `--near-duplicates` to the audit command to flag cross-split perceptual similarity (64-bit difference hash). Candidates require review, especially for fixed camera backgrounds; a truncated search is explicitly reported as incomplete. See [methodology](docs/METHODOLOGY.md).

**Dataset-only audit:** use `finder-audit scan` to inspect split overlap and produce a manual review queue without a model. The optional secondary pHash prioritizes candidates without removing any. `finder-audit review` validates human decisions, `finder-audit iwildcam` checks WILDS metadata, and each run records local provenance in `run.json`. See [commands, source attribution and limitations](docs/UPSTREAM_DESIGN.md) and the [measured hash challenge](experiments/HASH_CHALLENGE.md). Camtrap DP and COCO Camera Traps metadata can be checked without downloading images. See the [metadata report guide](docs/METADATA_REPORT.md) and [reviewed local image import](docs/CAMTRAP_DP.md). For microscopy, [well metadata preflight](docs/MICROSCOPY_WELLS.md) checks declared well, plate and batch splits without opening images. The [site/channel inventory](docs/MICROSCOPY_SITES.md) checks declared file coverage by acquisition, well and field of view. The [local TIFF check](docs/MICROSCOPY_TIFFS.md) additionally verifies selected grayscale channel files without reducing their bit depth. An [explicit tensor input contract](docs/MICROSCOPY_TENSORS.md) prepares ordered float32 channels without RGB conversion or fitted scaling. The [trusted local ONNX check](docs/MICROSCOPY_ONNX.md) verifies classifier input/output compatibility without claiming accuracy. The [paired channel replacement audit](docs/MICROSCOPY_ABLATION.md) measures fixed-target probability changes with an explicit baseline and unchanged-input control. The [trained plate-held-out pilot](experiments/CPJUMP1_CELLLINE_RESULTS.md) audits a fitted two-channel baseline on real images and flags acquisition-order confounding. The [acquisition order preflight](docs/MICROSCOPY_ACQUISITION.md) flags separation of class labels by declared acquisition order even across separate plates. For sequence-level ground truth, [event prediction metrics](docs/SEQUENCE_PREDICTIONS.md) evaluate complete events instead of treating their frame labels as verified. Use `finder-audit sequence-scores` to evaluate complete supplied frame probabilities with event labels and known/new-group metrics. The [temporal proximity audit](docs/EVENT_TEMPORAL.md) counts cross-partition event pairs within explicitly declared group/clock intervals. [Temporal review components](docs/TEMPORAL_COMPONENTS.md) group transitive neighbors at an explicit gap and quantify crossing support without reassigning records. [Candidate event support](docs/CANDIDATE_SUPPORT.md) counts unique event pairs from a verified scan instead of treating every similar frame pair as independent. [Fixed-test chronology](docs/EVENT_CHRONOLOGY.md) compares hypothetical training support before an unchanged future test window at explicit elapsed-time gaps. [Paired event predictions](docs/PAIRED_EVENT_PREDICTIONS.md) compares two complete predictions on the same declared test events, without silently dropping unmatched records. The optional `--class-support` flag adds balanced accuracy and exposes single-class prediction concentration. For complete frame probability exports, use `finder-audit paired-sequence-scores` on a shared class order. Add `--class-support` for anonymous class recall and balanced accuracy within each fixed test scope. For either sequence-score command, add `--calibration` to inspect event-level Brier score, log loss and confidence reliability; small samples limit interpretation.

[Controlled position audit](docs/POSITION_AUDIT.md): compare intact visual content translated on a fixed padded canvas, using complete event probabilities and a repeated center control. Positional sensitivity is not proof of shortcut learning.

[Independent Copydays challenge](experiments/COPYDAYS_RESULTS.md): the fixed hashes missed most strongly edited copies (only 8/229 found even in their union). A complete scan is not proof of no leakage.

[Visual review (offline)](docs/VISUAL_REVIEW.md): compare candidate thumbnails and download a complete validated review queue. The private HTML contains image content.

[Experimental geometry scan](docs/GEOMETRY.md) searches matching local regions without a hash prefilter.

## Evidence and status

- [Controlled synthetic benchmark](docs/SYNTHETIC_BENCHMARK.md): 200 training, 160 test images.
- [Real-image pilot](experiments/REAL_PILOT.md): 120 photographs, six cameras, two species, one selected image per event.
- [Methodology and limitations](docs/METHODOLOGY.md): design, interpretation and evidence thresholds.
- [Roadmap](ROADMAP.md): stronger real baseline, group-aware uncertainty and integrations.

## Development

```bash
python -m unittest discover -s tests -v
```

Code is [MIT licensed](LICENSE); this does not change the licenses of external data or model weights. No wildlife images or externally sourced model weights are included in this repository.

Scientific foundations: [Recognition in Terra Incognita](https://arxiv.org/abs/1807.04975) · [WILDS](https://wilds.stanford.edu/datasets/) · [Caltech Camera Traps](https://lila.science/datasets/caltech-camera-traps) · [Camtrap DP](https://camtrap-dp.tdwg.org/).
