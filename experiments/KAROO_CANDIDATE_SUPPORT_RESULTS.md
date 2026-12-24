# Reusable candidate-event support: locked Karoo regression

[Guide](../docs/CANDIDATE_SUPPORT.md) · [Aggregate](KAROO_CANDIDATE_SUPPORT_METRICS.json)
· [Prior visual review](KAROO_CANDIDATE_REVIEW_RESULTS.md)

The `candidate-support` CLI reproduces the earlier cross-partition
candidate support and clock-gap counts using a finished Finder scan rather
than a bespoke analysis. This is a regression on the **same** Karoo cohort,
not an independent study or a new performance result. All original ordered
byte and pixel digests matched after reacquisition. Whole-image envelopes
and a fixed placeholder label were supplied only to satisfy the scan
manifest contract; these are neither animal bounding boxes nor frame-level
ground truth. No model was evaluated.

The complete dHash scan processed all 240 frames from 80 declared events
at distance ≤6. All 20 returned cross-split image pairs represented only
four different event pairs involving seven events. No same-event frame
pair crossed the split. With explicit recorded-clock metadata:

| Maximum inclusive gap | Cross-split frame pairs | Distinct event pairs |
|---|---:|---:|
| All returned pairs | 20 | 4 |
| 0 s | 0 | 0 |
| 60 s | 0 | 0 |
| 600 s | 12 | 2 |
| 3600 s | 19 | 3 |
| 86400 s | 19 | 3 |

All counts matched the separately published locked review. We intentionally
supplied **no duplicate review CSV**: the earlier visual-content categories
are not equivalent to duplicate-truth annotations. All twenty are
unreviewed in this run. The difference in support is not a precision
estimate or a proof of dependence or independence. Source clocks are not
independently verified. The original benchmark is unchanged.

## Reproduce

Follow the pinned acquisition and preflight steps in
[KAROO_EVENT_RESULTS.md](KAROO_EVENT_RESULTS.md), then:

```sh
PYTHONPATH=src python experiments/karoo_temporal.py prepare --archive runs/karoo/source.zip --directory runs/karoo/temporal
PYTHONPATH=src python experiments/karoo_candidate_support.py prepare --directory runs/karoo
finder-audit scan --manifest runs/karoo/scan-manifest.csv --output runs/karoo/scan
finder-audit candidate-support --run runs/karoo/scan --manifest runs/karoo/scan-manifest.csv --clock runs/karoo/candidate-clock.csv --report-locale pt-BR --output runs/karoo/support
PYTHONPATH=src python experiments/karoo_candidate_support.py check --directory runs/karoo --output runs/karoo/support-check.json
```

The check compares every gap and both support units against the previous
study. The published aggregate excludes the per-run source fingerprints;
the full local run preserves them. No photos, manifest rows, raw scan,
event identifiers or timestamps are distributed.

## Resumo em português

O comando agora reproduz o resultado do estudo Karoo sem um script
específico de contagem: 20 pares de imagens em partições diferentes,
mas apenas quatro pares de eventos distintos. Os 19 pares de imagens
com até uma hora de distância registrada correspondem a três pares de
eventos. O resultado é uma regressão do mesmo conjunto, não uma nova
validação independente. Não convertemos as observações visuais anteriores
em rótulos de duplicação: os 20 pares permanecem não revisados nessa
execução. Nenhuma imagem, partição ou avaliação foi modificada.
