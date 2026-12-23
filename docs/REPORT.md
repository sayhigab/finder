# Read and share an offline Finder report

[Português brasileiro](REPORT.pt-BR.md)

Finder's report is a self-contained HTML file with no remote scripts, fonts or
services. It includes a model overview, split-overlap counts, perceptual search
status, paired-mask tables, camera-level uncertainty, and expandable camera
and class details. It does not train a model or assign a pass/fail score.

## Create a report in your language

From the clone root with the virtual environment activated:

```bash
python -m pip install -e ".[demo]"
python -m finder_audit demo --report-locale en --output runs/report-demo
```

Open `runs/report-demo/report.html` in a browser. For Brazilian Portuguese,
change `--report-locale en` to `--report-locale pt-BR`. Both flags also work
with the `audit` command. The synthetic demo is explicitly identified in the
report; its scores are not evidence about real wildlife.

## Translate or summarize a finished audit without rerunning inference

```bash
python -m finder_audit render-report --run runs/report-demo --report-locale pt-BR --report-summary-only --output runs/report-share
```

The command verifies the completed original run's configuration digest and
audit JSON size and hash. It creates a new `report.html` and `run.json` with
source-run integrity identifiers. It does not load a model, open images,
rewrite the original files, or copy the detailed audit JSON. Use a fresh
output folder outside the original run.

`--report-summary-only` hides camera and class breakdowns from the HTML.
Model names and aggregate metrics remain. If you create a fresh audit with
this flag, its `audit.json` is **still detailed**. For sharing an HTML summary
alone, review its contents first, especially model names and small-group
aggregate metrics. It is not anonymization or a guarantee of confidentiality.

## Interpret what is visible

- The overview compares **original** accuracy in declared seen and unseen
  camera groups, with sample counts. Missing group support is displayed as
  unavailable, never zero. The difference is descriptive; declared train
  groups do not prove what a pretrained model saw.
- Split overlap counts keys that span declared splits, not affected images.
  Near-duplicate candidates are not confirmed duplicates, and an incomplete
  search does not prove absence of leakage.
- In paired interventions, the original accuracy is calculated on the same
  subset as each perturbation; random masks may have fewer samples. A
  positive accuracy drop means performance fell.
- The fixed true-class score calculation uses paired compatible probability
  mappings. The camera-level bootstrap, where available, describes uncertainty
  across camera groups, not independent images or a causal effect.
- The full report uses native expandable sections and scrollable tables.
  All numbers come from the audit JSON and localization is display-only. No
  model results are recalculated or changed.


New audits include a **Foreground vs same-area control** panel. All three
accuracy values use the same supported images; the difference is the foreground
drop minus the control drop. Positive values indicate a larger foreground
decrease. Score support requires compatible mappings for all three inputs.
Equal-camera contrasts and intervals describe supported groups, not causality.
Older audits explicitly state that this summary was not recorded.

**Capture-event support** also compares frame outcomes averaged equally by
declared sequence, then equally across cameras. It shows event and image
support, long/mixed-label sequences, and the descriptive hierarchical interval
or the reason it is unavailable. Event means are not event-level classifier
predictions. No raw sequence IDs are newly exposed. See the
[capture-event methodology](METHODOLOGY.md#capture-event-weighting-and-hierarchical-uncertainty).
