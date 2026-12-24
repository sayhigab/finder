# Compare duas previsões nos mesmos eventos

Use `finder-audit paired-event-predictions` para comparar duas
classificações **por evento** já obtidas em um teste fixo. Não são
necessários modelos, imagens, probabilidades ou treino. Para probabilidades
por quadro que precisam ser agregadas, consulte
[previsões por sequência](SEQUENCE_PREDICTIONS.pt-BR.md).

Declare a verdade de teste e as duas exportações de previsões em arquivos
separados. Assim, uma previsão ausente não reduz silenciosamente o teste.
Colunas exatas dos CSVs:

```csv
event_id,stratum,label
evento-a,camera-1,raposa
evento-b,camera-1,veado
evento-c,camera-2,raposa
```

Primeiro modelo (first.csv):

```csv
event_id,prediction
evento-a,raposa
evento-b,raposa
evento-c,raposa
```

Segundo modelo (second.csv):

```csv
event_id,prediction
evento-c,veado
evento-a,raposa
evento-b,veado
```

O arquivo de metadados é o conjunto de teste declarado, não um manifesto
com treino. Cada arquivo deve conter exatamente uma linha para cada ID.
A ordem pode variar. IDs duplicados, ausentes ou adicionais, classes em
branco e cabeçalhos incorretos são rejeitados. IDs, estratos e classes
devem ser textos não vazios, sem espaços nas extremidades ou caracteres
de controle, com até 256 caracteres. Classes são comparadas literalmente;
não são normalizadas ou inferidas. Uma classe prevista que não aparece na
verdade de teste conta como erro; o comando não valida o vocabulário
completo do modelo. Limites: 64 MiB e 100 mil eventos por arquivo,
até mil estratos declarados.

```sh
finder-audit paired-event-predictions --metadata metadata.csv --first first.csv --second second.csv --output runs/paired --report-locale pt-BR
```

No exemplo, os dois modelos acertam 2/3. Porém, só um evento é acertado
pelos dois; um é acertado apenas pelo primeiro e outro apenas pelo
segundo. A acurácia com peso igual por estrato é 75% contra 50%.
Não representa automaticamente equilíbrio por classe: depende da
definição de estrato informada.

Saídas: `paired_event_predictions.json`, `report.html`, `run.json`.
O JSON registra os hashes dos três arquivos e números anônimos de
estrato (ordenados pelo texto declarado), sem IDs de evento, classes,
nomes de estrato ou previsões individuais. Contagens pequenas podem
permitir inferências; revise antes de compartilhar. Diferença positiva
significa segundo menos primeiro, em pontos percentuais, não aumento
relativo. O relatório é descritivo: não prova independência,
significância, causalidade ou vazamento.

```sh
finder-audit render-metadata-report --run runs/paired --output runs/paired-en --report-locale en
```

Veja o [piloto real de Mountain Zebra](../experiments/MOUNTAIN_ZEBRA_PILOT_RESULTS.md)
com exportação local opcional das previsões.
