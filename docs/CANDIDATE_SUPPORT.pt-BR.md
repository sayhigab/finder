# Suporte de candidatos por evento

Uma grande quantidade de pares de imagens semelhantes pode representar
poucos eventos de captura. Após um `scan` ou `scan-geometry`, conte os
candidatos retornados como pares de imagens e como **pares únicos de
eventos distintos declarados**.

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --output runs/support
```

Use o manifesto e os arquivos locais exatos da busca original. A
configuração, o resultado, o manifesto e os bytes das imagens na ordem
original devem corresponder ao registro concluído. Esses hashes verificam
integridade local, não a autoria ou o histórico de treinamento.
O comando não busca novos candidatos nem modifica imagens ou partições.
Verifica os bytes locais e a geometria declarada, sem inferência.

Opcionalmente, use o CSV completo da fila de revisão, sem modificar as
identidades ou medições dos candidatos. Sem CSV, todos são não revisados.

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --review reviewed.csv --output runs/review-support
```

O par não ordenado de chaves `(group, sequence)` conta uma única vez,
independentemente da quantidade de quadros ou combinações de partições.
Quadros do mesmo evento em partições diferentes são contabilizados
separadamente. Decisões heterogêneas, inclusive entradas não revisadas,
resultam em um par de eventos com revisão mista, sem voto majoritário.

## Relógio opcional

Forneça uma linha CSV para **cada** chave declarada no manifesto, mesmo
para eventos sem candidatos. Chaves devem corresponder ao manifesto
após sua leitura normal. Preencha os três campos de relógio ou deixe todos
vazios:

```csv
group,sequence,clock_id,start_seconds,end_seconds
camera-a,event-1,recorded-clock-a,100,105
camera-a,event-2,recorded-clock-a,165,170
camera-b,event-1,,,
```

Declare segundos inteiros não negativos até 2^63−1, em domínio de relógio
explícito, com início menor ou igual ao fim. O Finder não infere horários
por nomes de arquivos ou datas de modificação. Domínios em grupos
diferentes não são comparáveis. Pares de quadros do mesmo evento não entram
nos intervalos. Para eventos distintos comparáveis, o intervalo é
`max(0,start_a-end_b,start_b-end_a)`. As contagens são acumuladas e
inclusivas em 0, 60, 600, 3600 e 86400 segundos; relógios ausentes e
incompatíveis têm categorias próprias, não intervalo zero.

```sh
finder-audit candidate-support --run runs/scan --manifest dataset/manifest.csv --review reviewed.csv --clock events.csv --report-locale pt-BR --output runs/timed-support
finder-audit render-metadata-report --run runs/timed-support --report-locale en --output runs/timed-support-en
```

Saídas: `candidate_support.json`, `report.html` offline em inglês ou
português e `run.json`. Apenas contagens, categorias fixas e hashes são
publicados pelo comando; sem nomes de arquivos, chaves, notas, fotos ou
horários individuais. A busca e a revisão originais permanecem intactas.
Limites: 5.000 linhas de candidatos, 16 MiB para busca/revisão e até 500.000
linhas de manifesto/relógio (64 MiB). Uma busca interrompida pelo orçamento
original é sinalizada como incompleta. O resultado não prova duplicação,
independência ou precisão do detector. Veja a
[motivação no estudo Karoo](../experiments/KAROO_CANDIDATE_REVIEW_RESULTS.md).
