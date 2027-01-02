# NOAA: peixes pequenos e a resolução espacial do encoder

O [baseline global V2](NOAA_PRESENCE_V2_RESULT_20270102.pt-BR.md)
atingiu apenas 50% em imagens retidas, após treino/calibração separados.
Não reutilizamos esse retido para escolher o próximo modelo.

O [protocolo de tokens espaciais](NOAA_PRESENCE_PATCH_DEV_PLAN.txt)
SHA c4a5985a670125578dc33e84307ed0c769c66a0331cb049097da321ae55e10a8
pré-fixou centros dos patches espaciais do DINOv2 dentro das caixas
anotadas, sem tratar isso como máscara verdadeira de peixe. Negativos
somente de imagens rotuladas como vazias, sem usar fundos desconhecidos
de imagens positivas. Exigia oito pares por local de desenvolvimento.

O comando real abortou com `insufficient_patch_support`, sem treinar:
13 de 30 cenas positivas não cobriam sequer um centro de patch na
imagem inteira redimensionada de 224 × 224, deixando apenas 17 pares,
4/5/8 por local. Não houve problema de orientação ou dimensão de caixa
nesses 30 casos. Nenhuma imagem retida foi aberta pelo diagnóstico.

## Comparação geométrica sem modelo

Antes de alterar o método, medimos em metadados/caixas das 30 cenas de
desenvolvimento os centros de patches após o mesmo letterbox (14 × 14
pixels na entrada, com padding excluído). Mantivemos centro dentro
da caixa como critério, não reduzimos o mínimo de suporte.

| Geometria | Cenas com pelo menos um centro dentro da caixa | Suporte por local (ordenado) |
|---|---:|---|
| Inteira 224 × 224 | 17/30 | 4,5,8 |
| 2 × 2 tiles de 60% | 25/30 | 6,9,10 |
| 3 × 3 tiles de 40% | 28/30 | 8,10,10 |

Cada grade usa deslocamentos equidistantes, tiles de dimensões
arredondadas e letterbox próprio. O cálculo usa caixas reais, não
predições. Tiles 3 × 3 atendem o mínimo de suporte sem relaxamento,
embora custem até nove inferências de 224 por imagem e possam dividir
a anatomia. A imagem inteira deve continuar disponível na interface.
Os resultados **não medem presença detectada**, qualidade de máscara
nem identificação de espécie; mostram somente que os centros de patch
ficam geometricamente cobertos pelo peixe anotado com maior frequência.

Escolhemos o próximo ensaio de tiles fixos como candidato executável,
somente desenvolvimento/calibração já expostos, sem usar retido.
[Agregado](NOAA_PRESENCE_PATCH_DEV_AGGREGATE.json). Não treinar
espécie, não promover um limiar, preservar o resultado negativo anterior.
