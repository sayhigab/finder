# Associação espacial de cabeça, cauda e corpo: um teste real de ambiguidade

02/01/2027 UTC. O problema não é apenas localizar uma cauda em uma foto: se há vários peixes sobrepostos, ela pode pertencer a outro indivíduo. Um caráter anatômico só pode sustentar uma hipótese taxonômica quando está ligado ao peixe focal. Este ensaio mede a cobertura de três regras geométricas em anotações existentes, **não acurácia de identificação ou de detecção**.

Fonte: Prasetyo, Suciati e Fatichah (2022), [Fish and Fish Part Detection, Mendeley Data V1](https://doi.org/10.17632/pz9jpjtf7f.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O [arquivo disponibilizado pelo próprio repositório](https://data.mendeley.com/public-api/zip/pz9jpjtf7f/download/1) tem 40.733.630 bytes, SHA-256 `5ffc2b0007dc29002355a44174e36b1e8771d5b254e717aa2363098c9d379b89`. São fotos de peixes fora d'água, frequentemente sobrepostos, de um projeto de detecção de partes; não são Acanthurus brasileiro, nem fotos subaquáticas. A licença do depósito permite uso e adaptação com atribuição. Não copiamos imagens no Git.

## Pré-registro e resultado

[Plano congelado](FISH_PART_ASSOCIATION_PLAN.txt) antes do cálculo: A exige candidato único de cada parte pelo centro dentro da caixa do corpo anotado; B exige pelo menos 80% da área de cada caixa de parte dentro do corpo e candidato único; C adiciona exclusividade em relação a todos os corpos segundo B, centros separados por ≥0,35 da diagonal corporal (em pixels), sem interseção positiva entre as duas partes. É uma comparação retrospectiva de geometria: as anotações não têm vínculo individual cabeça–cauda–corpo, e podem conter partes incompletas de peixes que não possuem caixa de corpo inteiro.

Confirmamos 600 pares JPEG/rótulo YOLO, sem duplicata exata de bytes, 4.486 caixas (1.880 cabeças, 1.602 caudas, 1.004 corpos), 39 ajustes exclusivamente dentro da tolerância de arredondamento predefinida. Todos os JPEG foram verificados; oito datas aparentes de nomes de arquivo e um nome não interpretado. Datas, fotos e caixas não equivalem a indivíduos ou eventos independentes.

| Cena | Caixas de corpo anotadas | A: centro único | B: área ≥80% única | C: B + exclusividade |
|---|---:|---:|---:|---:|
| Nenhum corpo (20 cenas) | 0 | 0 | 0 | 0 |
| Um corpo (268 cenas) | 268 | 150 | 202 | 202 |
| Múltiplos (312 cenas) | 736 | 330 | 546 | 508 |
| Total | 1.004 | 480 | 748 | 710 |

B encontra 272 pares únicos que A não encontra, perde quatro dos pares de A e não troca o par quando ambos dão uma dupla única. C recusa 38 dos 748 pares de B por compartilhamento geométrico de uma parte. Entre os pares únicos B não houve recusa por interseção cabeça/cauda ou proximidade dos centros. Nenhum desses números representa pares biologicamente certos. As cenas sem corpo anotado ainda têm 102 caixas de cabeça e 51 de cauda; não podem ser tratadas como imagens vazias.

## Revisão visual independente de contrastes

Após o cálculo e antes de olhar os pixels, selecionamos o primeiro SHA-256 de quatro categorias de contraste: somente A, somente B com C aceito, B com parte compartilhada e corpo único sem par B. Dois leitores receberam separadamente somente imagens anonimizadas inteiras e anotações sobrepostas (H, T, B), sem o mapa de seleção, scores ou identificação taxonômica. Concordaram em cinco associações visualmente plausíveis e duas caudas indeterminadas nas quatro cenas. O conjunto escolhido para contraste não fornece uma estimativa de erro independente.

- B-only/C aceito: duas caudas tinham centros dentro do corpo; a área selecionou a cauda que ambos os leitores ligaram ao peixe focal.
- Um corpo anotado sem par B: ambos viram a continuidade da cabeça e cauda do peixe anterior; duas caixas de cauda satisfaziam B e a regra se absteve.
- B compartilhado: três corpos sobrepostos; os leitores distinguiram os três pares pela continuidade dos contornos. A geometria C recusou todos, um caso em que a forma visual acrescenta informação inexistente nas caixas.
- A-only em um dos dois corpos: **a caixa de cauda sobreposta foi aceita por C para o outro corpo**, apesar de ambos os leitores marcarem a cauda como indeterminada para ambos. A exclusividade baseada apenas em área ≥80% não percebe que o mesmo retângulo também intercepta o outro peixe e abrange duas caudas.

**Decisão:** C reduz uma parte da ambiguidade de B, mas não certifica pertencimento anatômico. Não usar A/B/C como autorização automática para interpretar caracteres. Preservar abstenção quando a continuidade corporal não for legível, e testar posteriormente um veto que considere obstáculos de oclusão/segmentação e pertença concorrente (inclusive evidência por centro ou área parcial), em novas cenas e com rótulos de vínculo independentes. Não ajustar limiar por causa dos quatro exemplos revisados.

Duas execuções byte-idênticas; [resultado agregado](FISH_PART_ASSOCIATION_DEV_AGGREGATE.json) SHA-256 `3ce00b7637b5cc01bc24906317a7bc8570ff99d6c94d91fe10982fd29ac84b84`. O arquivo privado mantém o original, a seleção e a revisão independente, com atribuição. Não se treinou modelo, não se gerou rótulo de espécie, nem se trocou o piloto Acanthurus.

```sh
PYTHONPATH=src:. python -m experiments.fish_part_association_geometry \
  /privado/Fish-and-Fish-Part-Detection-v1.zip docs/fish-keys/FISH_PART_ASSOCIATION_PLAN.txt
```
