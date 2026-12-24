# Avalie um classificador por sequência

O rótulo de uma sequência pode descrever um encontro registrado por
uma armadilha fotográfica mesmo quando alguns quadros não mostram o animal.
Não copie esse rótulo para todos os quadros para medir acurácia por imagem.
A API Python permite avaliação por evento, sem exigir caixas delimitadoras.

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

[Protocolo Snapshot Karoo por evento](../experiments/KAROO_EVENT_PROTOCOL.md)
(em inglês).
