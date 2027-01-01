# Acanthurus — sensibilidade de cor a ganhos artificiais por canal

01/01/2027 UTC. Este ensaio de desenvolvimento responde a uma limitação do
[comparador de paleta](SOURCE_PHOTO_PALETTE_DEV.pt-BR.md): um peixe pode
ser visto sob luz diferente, e a cor aparente do fundo varia. Um descritor
invariante não é necessariamente mais discriminativo. Comparámos três
alternativas na mesma população conhecida, sem treinar ou escolher exemplos
pelas respostas: HSV original (inclui brilho), cromaticidade RGB (remove
intensidade escalar) e cromaticidade após dividir cada canal pela sua média
no próprio recorte (remove também ganho uniforme por canal em aritmética
ideal). Esta última é simples e barata, mas pode apagar cor útil de
identificação. Não chamamos essa transformação de restauração física de
cores subaquáticas.

Plano [fixado antes dos resultados](ACANTHURUS_COLOUR_STRESS_PLAN.txt),
SHA-256 `497aa2820325fb54936eb2b40c2160b97fd99a846adc5d752b62afb206a84d9b`.
Os três ZIPs do banco16, manifesto/registro, hold e caixas são os
mesmos pinados em [replay anterior](ACANTHURUS_TRINDADE_DOCUMENTARY_REPLAY_20270101.pt-BR.md).
Somente os 14 focais autorizados da galeria histórica foram decodificados,
mantendo a exclusão de direitos. A comparação estritamente natural restringe
o conjunto a oito imagens (sem vistas de cardume), o que deixa cinco
consultas nominais suportadas em dois táxons-alvo, em vez de 12 em três.
As referências candidatas são limitadas pelo componente de procedência
de todo o registro, e nunca incluem a própria foto da consulta.

A cada consulta aplicamos, em RGB codificado de 8 bits, os ganhos inteiros
100/100/100, 55/85/100, 100/85/55 ou 70/70/70%, com arredondamento
fixo, sem clipping. A galeria não é alterada; todos os métodos recebem os
mesmos pixels focais. Os histogramas HSV e cromaticidade são os do
comparador anterior. O terceiro usa cromaticidade das razões R/média(R),
G/média(G), B/média(B), sem clipping para o histograma de 12×12 + zero;
média de um canal zero usa divisor 1 e o preto permanece no bin separado.
Não há pesos, ajuste por classe ou acesso a outros pixels.

## Resultados reais

Número de consultas cujo primeiro vizinho tem o mesmo nome nominal de
origem. Os denominadores são consultas do banco já visto, não amostras
independentes. A coluna de estabilidade conta a permanência do **mesmo
vizinho** após alterar a consulta, somada nas três perturbações.

| Método | Neutro /12 | Ciano /12 | Quente /12 | Escuro /12 | Vizinho mantido /36 |
|---|---:|---:|---:|---:|---:|
| HSV | 6 | 5 | 4 | 5 | 13 |
| Cromaticidade | 5 | 7 | 1 | 5 | 15 |
| Cromaticidade normalizada | 3 | 3 | 3 | 3 | 36 |

No subconjunto natural estrito:

| Método | Neutro /5 | Ciano /5 | Quente /5 | Escuro /5 | Vizinho mantido /15 |
|---|---:|---:|---:|---:|---:|
| HSV | 3 | 2 | 1 | 2 | 5 |
| Cromaticidade | 3 | 3 | 1 | 3 | 9 |
| Cromaticidade normalizada | 3 | 3 | 3 | 3 | 15 |

A afinidade média entre a foto e sua própria derivação (medida técnica
separada, não recuperação da galeria) para a normalização foi superior
a 0,9997 nas três alterações no conjunto misto. A invariância é
esperada em grande parte pela construção matemática. O resultado
também expõe o custo: a normalização perdeu três correspondências
nominais em condição neutra no conjunto misto, e uma imagem de cor
uniforme fica indistinguível de outra de cromaticidade uniforme diferente
(teste sintético explícito).

**Decisão:** não substituir o encoder, não alterar pesos nem adicionar
uma correção automática. Manter a medida como controle experimental para
estudar estabilidade de atributos, não como critério de identificação.
A estabilidade não prova que o vizinho seja correto. Respostas no
subconjunto estrito não compensam a perda de discriminação no conjunto
misto e são insuficientes para escolher um método. Nenhuma variante
constitui nova captura ou teste independente; os ganhos não modelam
dispersão, turbidez, profundidade ou luz física. O objetivo de 80%
permanece sem demonstração.

Duas execuções idênticas do [agregado](ACANTHURUS_COLOUR_STRESS_DEV_AGGREGATE.json),
SHA-256 `af7b278cc26d827fe11ce68874254964748fdcf5fe91111d06123c5c922281dd`.
Três testes funcionais verificam arredondamento, zeros e a perda de cor
global. Reproduzir offline, sem redistribuir fotos:

```sh
PYTHONPATH=src:. python -m experiments.acanthurus_colour_stress_replay \
  /privado/bank16 docs/fish-keys/ACANTHURUS_COLOUR_STRESS_PLAN.txt
```
