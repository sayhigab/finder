# Karoo: visual similarity and temporal dependence

[Protocol](KAROO_CANDIDATE_REVIEW_PROTOCOL.md) · [Aggregate JSON](KAROO_CANDIDATE_REVIEW_METRICS.json)
· [Original event benchmark](KAROO_EVENT_RESULTS.md)

The same 240 photographs from 80 events were reacquired. The entire original
preflight, ordered source byte fingerprints and decoded pixel fingerprints
matched. No new cohort was sampled. All 33 previously unresolved dHash
candidate pairs (distance ≤6) were visually compared by a single AI reviewer
on eleven private sheets, before joining recorded intervals and partitions.
The bottom 10% was hidden for display only; the hash input was not altered.

Every pair showed a clear difference in visible content, typically the
position, size, pose or visible portion of an animal against a recurring
background. This includes all 20 train/seen-test frame pairs. No pair was
classified as limited-subject or ambiguous under this particular descriptive
rubric. This is not independent duplicate ground truth: a changed pose or
position does not establish a different animal, encounter or independent
observation. The original benchmark remains unchanged.

| Scope | Frame pairs | Unique event pairs | Distinct visible content (frame pairs) |
|---|---:|---:|---:|
| All candidates | 33 | 8 | 33 |
| Cross-partition | 20 | 4 | 20 |
| Same partition | 13 | 4 | 13 |

The gap is measured between the **event intervals**, not individual frames.
Every candidate had comparable recorded times under the same-location
recorded-clock assumption. Cumulative counts:

| Inclusive maximum gap | All frames / events | Cross-partition frames / events |
|---|---:|---:|
| 0 s | 0 / 0 | 0 / 0 |
| 60 s | 3 / 1 | 0 / 0 |
| 600 s | 15 / 3 | 12 / 2 |
| 3600 s | 23 / 5 | 19 / 3 |
| 86400 s | 23 / 5 | 19 / 3 |

**19 of the 20** cross-partition frame candidates fell within one hour as
recorded, representing 3 of just 4 distinct event pairs. The other frame
candidate belongs to an event pair beyond 24 hours. Reporting frame counts
alone would substantially exaggerate independent support. Even visually
distinct captures may be temporally dependent, and a shared background can
dominate a global image hash. Neither observation establishes a duplicate,
the same individual, or a cause of the measured model accuracy. The recorded
clock is not independently verified; this small, visually preselected queue
does not estimate population-level risk or detector precision.

## Reproduction

Follow acquisition and preflight in the [original benchmark](KAROO_EVENT_RESULTS.md).
Then use the locked metadata archive and keep all intermediate sheets and
decisions private. No new training or image publication is required.

```sh
PYTHONPATH=src python experiments/karoo_event_candidate_review.py prepare --directory runs/karoo
# Review every numbered pair; copy queue.json to decisions.json and fill
# every observation according to the predeclared protocol. Do not infer labels.
PYTHONPATH=src python experiments/karoo_temporal.py prepare --archive runs/karoo/source.zip --directory runs/karoo/temporal
PYTHONPATH=src python experiments/karoo_event_candidate_review.py aggregate --directory runs/karoo --decisions runs/karoo/private-candidate-review/decisions.json --clock runs/karoo/temporal/locked.csv --output runs/karoo/candidate-review.json
```

An independent exhaustive bit-comparison over all 28,440 eligible frame
pairs reproduced the candidate digest, all frame/event support counts and
all cumulative gap counts. This checks arithmetic, not reviewer agreement.
The program rejects differing source fingerprints, incomplete decisions,
wrong candidate ordering and differing temporal metadata. A separate reviewer
may legitimately make different observations; their decision digest need not
match. The aggregate is provided rather than releasing row-level review
decisions or photographs.

## Resumo em português

Revisamos os 33 pares sinalizados pelo dHash nas mesmas 240 fotos do
benchmark Karoo. Todos apresentaram diferenças visíveis, como a posição do
animal. Mesmo assim, 19 dos 20 pares de fotos que cruzavam treino e teste
tinham eventos separados por até uma hora no relógio registrado. Esses 19
pares representam apenas três pares de eventos, não 19 observações
independentes. A revisão não confirma indivíduos distintos, sincronização
dos relógios ou ausência de dependência. Nenhuma foto foi removida e a
avaliação original não foi modificada. As imagens e decisões individuais
permanecem privadas.
