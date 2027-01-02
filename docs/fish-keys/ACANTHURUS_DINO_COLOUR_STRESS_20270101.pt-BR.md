# Robustez de cor no encoder congelado DINOv2

01/01/2027 UTC. A [triagem de cor simples](ACANTHURUS_COLOUR_STRESS_20270101.pt-BR.md)
encontrou um custo de discriminação ao remover a média de canais.
Duas imagens documentais de [A. mata](ACANTHURUS_MATA_DOCUMENTARY_CONTROLS_20270101.pt-BR.md)
também mostraram falsos consensos entre descritores. Perguntámos
se uma transformação de intensidade/cor seria melhor para o próprio
encoder de reconhecimento visual. Comparámos três opções: manter RGB
original, usar escala de cinza replicada nos três canais, e equilibrar
as médias dos canais antes de codificar. Todas usam o mesmo DINOv2-small
congelado, sem refinar pesos ou calibrar limiares.

## Desenho

Plano [fixado anteriormente aos scores](ACANTHURUS_DINO_COLOUR_STRESS_PLAN.txt)
SHA-256 `8b1f6c879fc6829781477cf8f8f5bdbc1c01b1f3c8dcec420cb83bd7ad59e35d`.
O computador de desenvolvimento reinicializou; os três ZIPs do banco16
e o ZIP de controles A. mata foram recuperados e conferidos
byte a byte por seus digests anteriores. O encoder oficial
`ed25f3a31f01632728cabb09d1542f84ab7b0056` foi restaurado com peso
SHA `ae1e99fcefd534ed978cdeb8326f08030c96e28b7a81ffcbc98a857c84d14be1`,
config SHA `1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d`.
Runtime CPU FP32 PyTorch 2.6.0+cpu, Transformers 4.48.3, safetensors
0.5.3, NumPy 2.3.5, Pillow 13.0.0. Sem rede durante inferência.

As 14 fotos focais da galeria histórica do banco16, as mesmas caixas
e componentes declarados, permanecem fixas. Um item retido não foi
decodificado. Cohorte estritamente natural: oito fotos, cinco consultas
suportadas de dois táxons-alvo. As duas fotos de *A. mata* são o mesmo
grupo documental fora da galeria; não entram nos escores das consultas
nominais da galeria. Verificámos os pins dos painéis e das caixas revisadas
antes de usar somente os focais sem letra.

Os ganhos simulados são aqueles da triagem de paleta anterior (neutro
100/100/100, ciano 55/85/100, quente 100/85/55, escuro 70/70/70,
em porcentagens dos valores RGB codificados). Só as consultas recebem
a alteração; as referências ficam neutras. A variante de equilíbrio
multiplica cada canal por média geral/média do canal, deixando canal
ausente em zero, arredonda e limita a 8 bits; a escala de cinza usa
Pillow L convertido para RGB. Aplica-se a mesma transformação de
pré-processamento a cada referência e consulta do método. Isso não
recupera cor física/intensidade nem simula a propagação de luz pela água.
Sem escolher o melhor ganho após o resultado.

## Resultados

Número de consultas cujo primeiro vizinho coincide no rótulo nominal
da fonte. Estabilidade é contagem de vizinhos **exatamente iguais**
à consulta neutra nas três perturbações, não acurácia.

| 14 focais históricos | Neutro /12 | Ciano /12 | Quente /12 | Escuro /12 | Mesmo vizinho /36 |
|---|---:|---:|---:|---:|---:|
| RGB | 9 | 9 | 8 | 8 | 24 |
| Cinza | 8 | 8 | 8 | 8 | 32 |
| Equilíbrio de canais | 9 | 9 | 9 | 9 | 36 |

| Natural estrito | Neutro /5 | Ciano /5 | Quente /5 | Escuro /5 | Mesmo vizinho /15 |
|---|---:|---:|---:|---:|---:|
| RGB | 5 | 5 | 5 | 5 | 15 |
| Cinza | 4 | 3 | 3 | 3 | 12 |
| Equilíbrio de canais | 4 | 4 | 4 | 4 | 15 |

No conjunto misto, o equilíbrio preservou os 12 vizinhos neutros em
cada alteração. A média da similaridade entre os embeddings de cada
foto e de sua própria derivação foi 0,9953–0,9982. O ganho de
estabilidade não veio acompanhado por correspondência adicional
na condição neutra, e o subconjunto natural perdeu uma correspondência
que o RGB conservou sob todos os ganhos.

## O controle fora da galeria é decisivo

V e W têm rótulo documental *A. mata*, não representado. No RGB,
o ganho quente mudou ambos os nomes mais próximos para *A. bahianus*;
neutro, ciano e escuro deram *A. chirurgus* em V e *A. coeruleus* em W.
Cinza foi estável nas duas fotos, sempre *A. coeruleus*. Equilíbrio
foi estável, mas com *A. chirurgus* em V e *A. bahianus* em W.
Nenhuma dessas pistas coincide com *A. mata*. Todos os resultados
continuam em abstenção, sem confiança numérica e sem identificação de
espécie aceita. Uma regra de estabilidade à cor isoladamente **não**
detectaria estes desconhecidos. Duas fotos do mesmo estudo não
constituem quatro, oito ou 24 amostras independentes.

**Decisão:** não trocar o pré-processamento padrão, não incorporar
estabilidade como uma confirmação de espécie. Manter as alternativas
como ensaios de sensibilidade e conservar os resultados negativos
para orientar um teste de rejeição futuro, com grupos independentes.
Esta coorte de desenvolvimento não sustenta 80% de acerto.
Não há novas fotos ou dados de treinamento neste replay.

[Agregado](ACANTHURUS_DINO_COLOUR_STRESS_DEV_AGGREGATE.json) e script:

```sh
PYTHONPATH=src:.:/privado/runtime-dino/deps python -m experiments.acanthurus_dino_colour_stress_replay \
  /privado/bank16 docs/fish-keys/ACANTHURUS_DINO_COLOUR_STRESS_PLAN.txt \
  /privado/Finder-Acanthurus-mata-documentary-controls-20270101.zip /privado/runtime-dino
```

Duas execuções byte-idênticas, SHA-256
`f53bda3148ffbcabbfdbf069bc003a8d22d436204bddd210cab3538e22d253df`.

A [comparação posterior de resolução](ACANTHURUS_DINO_RESOLUTION_20270102.pt-BR.md)
reutiliza os recortes e a condição RGB neutra, sem criar uma coorte de teste.
