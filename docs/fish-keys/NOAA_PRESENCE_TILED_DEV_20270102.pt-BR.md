# NOAA: tiles 3×3 permitem ajuste, localização ainda insuficiente

O [plano pré-fixado](NOAA_PRESENCE_TILED_DEV_PLAN.txt), SHA
efcbbfbc6516e1993f1783fe05143a9c422064e04551c0fe773264ac7013ebf5,
foi executado de ponta a ponta. Só desenvolvimento/calibração da
seleção V2. As imagens retidas não foram abertas nesse experimento;
nenhum ajuste a partir de escore retido.

O método inteiro tinha 17/30 positivos com centro de patch dentro de
caixa, insuficientes para treinar. Três por três tiles de 40% da imagem
com sobreposição fixa obtiveram os 28 pares previstos, suporte por
local 8/10/10. Dois pares foram excluídos conforme o plano, sem
substituir imagens. Seleção de até oito patches por imagem antes da
inferência, positivos por centro dentro da caixa anotada, negativos
apenas de cenas vazias. Não tratar a caixa como máscara de peixe.

No CPU do ambiente experimental: 202 chamadas do encoder nos tiles
escolhidos de desenvolvimento, 352 patches de ajuste logístico
equilibrado por classe e imagem; objetivo 0,693147→0,576190.
Calibração: 40 imagens, nove chamadas por imagem (360 totais),
mediana de 1,810 s/imagem para tiles e escore; não medida no Windows do
Gabriel. Limiar foi escolhido somente nessas imagens de calibração,
resultado não independente e possivelmente otimista.

| Método | BA na calibração |
|---|---:|
| CLS global V2 | 57,5% |
| Baseline metadados V2 | 50% |
| Tokens de tiles 3×3 | 65% |

Tiles: TP 11 / TN 15 / FP 5 / FN 9, recall peixe 55%,
especificidade vazio 75%. BA por local 70% e 60%; recall 40% e 70%,
especificidade 100% e 50%. Ordem de pares: peixe acima em 10/20,
vazio acima em 10/20. A BA de calibração melhorou em 7,5 p.p. em
relação ao CLS, mas a ordenação pareada ficou no acaso e a
localização é fraca: somente 2/20 centros do patch mais bem pontuado
caíram dentro de uma caixa; 13/20 imagens tinham algum centro de
patch dentro de caixa com os tiles.

**Não promover o método.** A chegada de um centro geométrico dentro
da caixa resolve o suporte de ajuste, mas não comprova que o modelo
tenha aprendido a localizar o peixe. Nove inferências custam mais
do que uma; a melhoria de calibração não estabelece generalização.
O retido do CLS continua em 50% de BA, não é reutilizado para
este ajuste, e não há acurácia de espécie ou validação brasileira.

[Resultado agregado](NOAA_PRESENCE_TILED_DEV_AGGREGATE.json); código
e testes sem vetores, pesos ou imagens individuais.

## Decisão de engenharia

- CLS global é rápido mas falhou no retido.
- Tiles melhoram cobertura geométrica, porém o melhor patch raramente
  coincide com o peixe e o ranqueamento pareado é fraco: manter só
  como diagnóstico, sem reajustar sobre a calibração observada.
- Propostas de localização ou detector treinado com supervisão
  espacial explícita merecem teste independente; o OWLv2 já localizou
  bem muitas caixas positivas DeepFish, mas propôs peixe também em
  imagens vazias. Avaliar presença/rejeição separadamente e evitar
  corte irreversível. Priorizar fontes com gravação, classe vazia
  explícita e direitos por ativo, sem supor que ausência de anotação
  é ausência de peixe.
