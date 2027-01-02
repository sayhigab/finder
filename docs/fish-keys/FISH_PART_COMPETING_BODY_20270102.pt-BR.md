# Veto de pertinência concorrente de partes: o custo da abstenção

Seguimento de [associação geométrica C](FISH_PART_ASSOCIATION_20270102.pt-BR.md), 02/01/2027 UTC. A relação de uma parte com um peixe específico não está anotada na fonte. O objetivo é comparar soluções, não demonstrar acurácia.

Fonte e atribuição: Prasetyo, Suciati e Fatichah (2022), [Fish and Fish Part Detection, Mendeley Data V1](https://doi.org/10.17632/pz9jpjtf7f.1), CC BY 4.0. Mesmo arquivo de 40.733.630 bytes, SHA-256 fixado no [plano](FISH_PART_COMPETING_BODY_PLAN.txt) antes de executar as regras. Fotos de pescado fora d'água, não Acanthurus nem um conjunto brasileiro. As quatro cenas da revisão anterior foram excluídas do cálculo principal por hash. As 596 restantes não são grupos biológicos independentes: os resultados são retrospectivos.

Comparamos C com duas alternativas distintas, mais a combinação: D recusa o par se o centro de qualquer parte estiver dentro de outro corpo anotado; E recusa se pelo menos 20% da área da parte estiver dentro de outro corpo (fração complementar ao 80% da regra C); F exige passar ambas. Nenhuma alternativa introduz nova associação ou desempate.

| Coorte | Corpos anotados | C | D | E | F |
|---|---:|---:|---:|---:|---:|
| Uma caixa corporal (266 cenas) | 266 | 201 | 201 | 201 | 201 |
| Múltiplas (310 cenas) | 731 | 507 | 390 | 209 | 209 |
| Total (inclui 20 cenas sem corpo) | 997 | 708 | 591 | 410 | 410 |

Entre os 708 pares de C, 117 foram recusados por ambos os critérios, 181 por E somente e nenhum por D somente. Resultado: F e E coincidiram **neste conjunto**, não em geral; há um caso sintético em que um corpo concorrente pequeno contém o centro, mas cobre menos de 20%. As quatro cenas de desenvolvimento anteriores tiveram sete corpos, dois pares C, um par D/E/F. A nova regra recusa o exemplo anterior de cauda sobreposta, mas não prova tratar todas as oclusões.

Na seleção preestabelecida, três categorias multi-corpo tinham cenas: somente E (131), ambos (93) e F mantido (150); as categorias somente D e mista D/E somente estavam vazias. O primeiro SHA disponível por categoria produziu três imagens distintas, embaralhadas por hash. O analista examinou as imagens inteiras/caixas sem abrir o mapa de seleção, registrou os vínculos e só então leu a saída. É **uma leitura de desenvolvimento, não revisão independente nem verdade de referência**.

- Na primeira cena, as duas caudas superiores se sobrepõem e a caixa de outra cauda está congestionada. C aceita os três pares; F se abstém. D mantém uma delas. Há também pares cuja ligação parece clara (dois peixes inferiores), recusados por D/E. Em uma caixa da terceira linha houve discrepância de leitura do rótulo H3/H4 no overlay; não foi computada como acerto.
- Na segunda cena, duas caudas são visualmente distinguíveis pela continuidade dos dois peixes. C aceita as duas; D recusa uma; E/F recusam ambas.
- Na terceira cena, um peixe horizontal superior tem associação visualmente plausível entre cabeça e cauda; C/D/E/F mantêm essa hipótese. Os outros dois corpos ficam sem par C, embora uma ligação pareça visível pela continuidade.

**Decisão:** nenhuma das regras merece ser adotada como autorização para usar um caráter de espécie. E/F retiram 298 dos 708 pares C (42,1%), incluindo vínculos visualmente plausíveis. D é menos destrutiva (117/708), mas conserva colisões de partes que a leitura visual não resolve. O ganho potencial não compensa converter geometria em certeza: preservar as regras como sinal de risco de oclusão, e buscar continuidade em máscaras ou anotações explícitas de identidade para validar pertencimento, incluindo corpos não anotados. Não houve treino, alteração da classificação, promoção de gênero ou inferência de espécie.

[Agregado reproduzível](FISH_PART_COMPETING_BODY_DEV_AGGREGATE.json), duas execuções idênticas, SHA-256 a961cc65c46418423b40d701a0f6562c27e9e3f85d777753632d1fe87c3efbf1. As imagens, mapa e leitura do analista permanecem no arquivo privado com atribuição. Acanthurus brasileiro continua o piloto.

```sh
PYTHONPATH=src:. python -m experiments.fish_part_competing_body \
  /privado/Fish-and-Fish-Part-Detection-v1.zip docs/fish-keys/FISH_PART_COMPETING_BODY_PLAN.txt
```
