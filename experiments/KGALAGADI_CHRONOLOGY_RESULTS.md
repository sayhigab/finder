# Independent fixed-test chronology metadata check

[Locked protocol and source fingerprints](CAMDEBOO_CHRONOLOGY_PROTOCOL.md) ·
[Camdeboo negative preflight](CAMDEBOO_CHRONOLOGY_PREFLIGHT.json) ·
[Kgalagadi metrics](KGALAGADI_CHRONOLOGY_METRICS.json) ·
[CLI guide](../docs/EVENT_CHRONOLOGY.md)

## Camdeboo: stop, not a zero-risk finding

The first source, [Snapshot Camdeboo](https://lila.science/datasets/snapshot-camdeboo)
season 1, had 30,551 image metadata records for 12,132 events and 20
locations. One event was incomplete (two of three declared frames), and
all 30,551 recorded `datetime` strings were empty. We neither reconstructed
its missing frame nor substituted file-name times. There were no eligible
domains for the planned fixed future test, and the CLI rejected the plan.
The absence of time evidence is not evidence of temporal separation.

## Kgalagadi: a different park, unchanged protocol

The predeclared fallback [Snapshot Kgalagadi](https://lila.science/datasets/snapshot-kgalagadi)
season 1 contained 10,357 metadata image records and 3,611 structurally
complete events from 20 declared locations. The source page's published
image availability count is lower than the metadata record count; no
images were opened and no image availability or identities are inferred.

All 3,611 events had valid recorded time intervals within the assumed
same-location clock. The last ceil(20%) of each domain by event start,
keeping ties together, produced 730 fixed test events and 2,881 initial
training events. All training events ended strictly before their domain's
earliest test start. The fixed-gap audit yielded:

| Inclusive exclusion gap | Training retained | Earlier training excluded | Fixed test events with retained same-domain training |
|---|---:|---:|---:|
| 0 s | 2,881 | 0 | 730 |
| 60 s | 2,881 | 0 | 730 |
| 600 s | 2,873 | 8 | 730 |
| 3,600 s | 2,807 | 74 | 730 |
| 86,400 s | 2,745 | 136 | 730 |

Even at the fixed 24-hour threshold, 95.3% of the strictly earlier
training events remain and all 20 test domains retain at least one
training event. The test set never changes. This is an inventory of
hypothetical support, **not** a recommendation to use 24 hours: class
balance, repeated individuals, timestamp correctness, training sufficiency
and accuracy have not been evaluated. The withheld test domain is a future
window at a known location, not a novel-camera test. A separate direct
reference checked all 348,426 comparable train–test interval margins and
reproduced the complete aggregate.

## Reproduce

Download only the two metadata ZIP files linked from their official LILA
pages above. The exact SHA-256 values and archive member names are in the
protocol. Keep the private plans local.

```sh
PYTHONPATH=src python experiments/snapshot_chronology.py prepare --source camdeboo --archive runs/camdeboo/source.zip --directory runs/camdeboo/plan
# Camdeboo: inspect preflight.json; the fixed train/test plan is unsupported.
PYTHONPATH=src python experiments/snapshot_chronology.py prepare --source kgalagadi --archive runs/kgalagadi/source.zip --directory runs/kgalagadi/plan
finder-audit event-chronology --metadata runs/kgalagadi/plan/fixed-window.csv --gap-seconds 0 --gap-seconds 60 --gap-seconds 600 --gap-seconds 3600 --gap-seconds 86400 --report-locale pt-BR --output runs/kgalagadi/audit
PYTHONPATH=src python experiments/snapshot_chronology.py verify --metadata runs/kgalagadi/plan/fixed-window.csv --report runs/kgalagadi/audit/event_chronology.json --output runs/kgalagadi/check.json
```

No photos, event identifiers, private split plans, timestamps or coordinates
are distributed. Both sources are CDLA-Permissive according to the publisher.

## Resumo em português

Camdeboo: os 12.132 eventos não tinham horários utilizáveis. O Finder
recusou o teste em vez de presumir que os eventos eram independentes.
Em Kgalagadi, outro parque, foram verificados 3.611 eventos. O teste futuro
fixo manteve 730 eventos. Excluir hipoteticamente treinos separados do
teste por até 24 horas reduz o treino de 2.881 para 2.745 eventos, ainda
com algum treino em todos os 20 domínios de teste. Não há recomendação
de intervalo, avaliação de acurácia ou garantia de independência: trata-se
apenas do suporte dos metadados com relógios declarados.
