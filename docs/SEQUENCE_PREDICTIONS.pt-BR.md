# Avalie um classificador por sequência

O rótulo de uma sequência pode descrever um encontro registrado por
uma armadilha fotográfica mesmo quando alguns quadros não mostram o animal.
Não copie esse rótulo para todos os quadros para medir acurácia por imagem.
O Finder oferece um comando no terminal e uma API Python para avaliar
eventos, sem exigir caixas delimitadoras.

## Pelo terminal

Crie quatro arquivos locais. A tabela de eventos é a única com rótulos
de referência; as tabelas de quadros e probabilidades não contêm rótulo
de referência por imagem.

`events.csv`:
```csv
event_id,group,split,label
e1,camera-a,train,classe-a
e2,camera-a,train,classe-b
e3,camera-a,test,classe-a
e4,camera-b,test,classe-b
```

`frames.csv`:
```csv
frame_id,event_id
f1,e1
f2,e2
f3,e3
f4,e3
f5,e4
```

`scores.csv` (as probabilidades são um vetor JSON entre aspas):
```csv
frame_id,probabilities
f1,"[0.8,0.2]"
f2,"[0.1,0.9]"
f3,"[0.9,0.1]"
f4,"[0.3,0.7]"
f5,"[0.7,0.3]"
```

`classes.json`:
```json
{"schema_version":1,"labels":["classe-a","classe-b"]}
```

Execute:

```sh
finder-audit sequence-scores --metadata events.csv --frames frames.csv --scores scores.csv --class-order classes.json --output runs/sequence-audit --report-locale pt-BR
finder-audit render-metadata-report --run runs/sequence-audit --output runs/sequence-en --report-locale en
```

O exemplo tem dois eventos de teste (três quadros), um acerto e acurácia
por evento de 50%: acerta o evento do grupo conhecido e erra o do grupo
novo. Isso não é acurácia por quadro. O relatório separa partições e
grupos conhecidos/novos em relação aos grupos declarados de treino, não
ao histórico de treinamento comprovado do modelo. Nenhum modelo é executado.
O JSON e o HTML offline exportam contagens, métricas agregadas e hashes,
não IDs privados, nomes de rótulos ou escores individuais. As células
esparsas de confusão usam índices de classe a partir de zero, no contrato
de ordem registrado pelo hash.

As colunas devem coincidir exatamente com os exemplos. IDs de eventos
e quadros são únicos em suas respectivas tabelas. Cada evento precisa
ter pelo menos um quadro, e cada quadro pertence a um único evento e deve
receber exatamente um vetor de probabilidades na ordem de classes declarada.
As probabilidades devem ser números finitos entre 0 e 1, com soma unitária
dentro de 1e-6; não há normalização ou omissão automática de quadros.
Treino e teste são obrigatórios; validação é opcional. Sobreposição de grupos
é sinalizada. Limites: 64 MiB por CSV, 20 mil eventos, 100 mil quadros,
4.096 quadros por evento, 4.096 classes, 64 KiB de contrato de classes,
2 milhões de células de probabilidade. O relatório distingue ausência
de suporte de acurácia medida igual a zero.

## API Python

```python
from finder_audit.sequence_prediction import (
    pool_event_probabilities, sequence_prediction_metrics,
)

# Os índices seguem uma ordem explícita e estável de classes.
# Cada quadro tem previsões, não um rótulo de referência por imagem.
scores = pool_event_probabilities(
    ["quadro-1", "quadro-2", "quadro-3"],
    {"quadro-1": [0.8, 0.2], "quadro-2": [0.6, 0.4], "quadro-3": [0.1, 0.9]},
    class_count=2,
)
result = sequence_prediction_metrics(
    [("camera-a", "evento-a", 0, scores)],
    class_count=2,
)
```

A função de agregação exige cobertura exata dos quadros declarados:
sem IDs repetidos, previsões ausentes, classes inferidas ou remoção
silenciosa de quadros. Cada vetor deve ser uma distribuição de
probabilidade finita, na mesma ordem de classes. A saída é uma
distribuição média por evento. Se o modelo já fornece distribuição por
evento, não é necessário agregar. Calcular a média das características
antes da classificação pode produzir uma previsão diferente da média
das probabilidades. Defina a regra antes da avaliação.

A função de métricas recebe uma distribuição de probabilidade, um
índice de classe de referência e um ID único por evento. Informa acurácia
por evento, macro-F1 das classes presentes na referência, matriz de
confusão esparsa, média de acurácia por câmera e intervalo descritivo
por bootstrap hierárquico quando há suporte (pelo menos cinco grupos
e orçamento de cálculo suficiente). Em empate, usa o primeiro índice
da ordem declarada e contabiliza empates. Entrada vazia significa ausência
de acurácia medida. O resultado contém índices, contagens e métricas
agregadas, não IDs nem previsões individuais. Cabe ao usuário validar
identidade, composição e separação dos eventos com os metadados.
A API não decodifica imagens nem comprova os rótulos, independência
ou causalidade.

[Benchmark Snapshot Karoo por evento](../experiments/KAROO_EVENT_RESULTS.md)
(em inglês).

[Verificação do comando com as probabilidades reais do benchmark](../experiments/KAROO_SEQUENCE_SCORE_RESULTS.md) (em inglês).
