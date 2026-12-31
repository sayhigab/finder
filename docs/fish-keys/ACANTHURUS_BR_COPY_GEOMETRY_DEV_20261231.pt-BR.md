# Cópias digitais transformadas: fortalecer a barreira entre partições

31/12/2026 UTC. Experimento técnico de desenvolvimento, não validação de
identificação de espécie. As fotos e metadados continuam privados. Um
recorte, espelho, rotação ou recompressão de uma foto não é outra observação
independente. A triagem digital não confirma identidade biológica.

## Por que comparar

A triagem anterior usou igualdade exata, dHash/pHash de 64 bits e uma família
fixa de transformações. Isso é barato e escalável, mas pode perder cópias
recortadas fora do centro. Antes de medir, comparamos caminhos distintos:

1. **Hash global (controle):** dois hashes rápidos e limiar fixo Hamming ≤6;
   adeque-se à triagem inicial, sem usar seu resultado como prova de
   independência.
2. **Hash global com cinco transformações:** original contra espelho,
   rotação 90/180/270° e recorte central 80%, nos dois sentidos. Reutiliza
   o protocolo anterior e mantém todo candidato do controle.
3. **Correspondência local SIFT/homografia:** usa pontos em comum e
   reciprocidade dos descritores; não depende da semelhança global nem do
   rótulo. Também testamos reflexão explícita, pois o SIFT não é
   inerentemente invariante a espelhamento. É mais caro e pode casar texto,
   marca d'água ou fundo em vez do próprio peixe.

A comparação avalia candidatos (não vincula automaticamente ativos).
O critério de utilidade é a recuperação de cópias artificiais de origem
conhecida e o custo/carga de revisão de candidatos reais, sem regular
limiares a partir do desempenho. Se houver uma vantagem material de
geometria, usar como segunda triagem em bancos pequenos antes de congelar
partições. Em bancos grandes, medir orçamento e informar cobertura parcial;
não prefixar por hash global, pois isso pode eliminar justamente o recorte
que se deseja encontrar.

## Plano congelado antes de pontuar

O [script de comparação](../../experiments/fish_geometry_copy_compare.py)
foi fixado antes da primeira pontuação
(SHA-256 `2adec95ec1c5fc8ae6e2f3732100968a055c05a682d5fa75461855e458aee398`).
Banco exato do snapshot 16: 85 originais e três arquivos de metadados
restaurados com o CLI existente, hashes verificados e 14 referências de
galeria após filtro de direitos. O arquivo suspenso e aliases por bytes,
localizador ou grupo de duplicatas declarado são excluídos **antes de
decodificar**. Só direitos declarados verificados e licença permitida;
decodificador RGB/EXIF estrito existente. Nenhuma conversão de direitos
ou de modalidade; se o decoder rejeitar, o ativo fica fora do ensaio.

- Todos os pares de originais decodificáveis — sem prefiltrar por rótulo,
  evento, método de aquisição ou semelhança prévia.
- Até 12 originais distintos, previamente definidos pela ordem crescente
  de SHA-256 entre decodificáveis, sem escolha por resultado. Para cada
  original, cinco cópias sintéticas: JPEG qualidade 50/redimensionar maior
  lado até 480; recorte fora do centro (5% a 75% em ambos os eixos);
  rotação 90°; espelho; e recorte + rotação + JPEG. As cópias existem
  só durante o teste e não são acrescidas ao banco.
- SIFT/homografia do Finder: maior lado 640, máximo 256 pontos, razão
  0,75, ≥8 inliers, fração ≥0,5, cobertura convexa ≥1% em ambas as vistas,
  limiar reprojeção 3 px. Não alterar após pontuar.
- OpenCV 4.12.0.88 em ambiente temporário, CPU com uma thread OpenCV.
  Não há modelos treinados, pesos novos, serviços pagos, envio de fotos
  ou mudança de galeria/split. Duplicatas reais eventualmente propostas
  exigem análise individual, separada de detecção automática.

## Resultados reais — 82 originais, 3.321 pares

Um registro explicitamente suspenso foi excluído antes da leitura, nenhum
alias adicional alcançado, e dois outros originais não passaram pelo
decodificador estrito/tamanho. Todos os 82 restantes tinham descritores.
Dos pares reais, nenhum passou pelo hash global ou suas transformações;
um único par passou pela geometria, com ou sem espelho. Não há nenhum
grupo adicional de duplicatas confirmado.

| Cópia artificial, mesma origem conhecida | N | Hash original | Hash transformado | SIFT | SIFT + espelho |
|---|---:|---:|---:|---:|---:|
| JPEG reduzido | 12 | 12 | 12 | 11 | 11 |
| Recorte fora do centro | 12 | 0 | 0 | 11 | 11 |
| Rotação 90° | 12 | 0 | 12 | 11 | 11 |
| Espelho | 12 | 0 | 12 | 3 | 11 |
| Recorte + rotação + JPEG | 12 | 0 | 0 | 10 | 10 |
| Total | 60 | 12 | 36 | 46 | 54 |

União dos hashes transformados com a geometria = 57/60 cópias artificiais:
36/36 nas três categorias totalmente cobertas pelos hashes e 21/24 nas duas
categorias de recorte. O ganho é de detecção **digital** nesse ensaio de
recortes artificiais de 12 fotos, não uma métrica de espécie, de
independência, de taxa de falsas aceitações ou de todos os recortes
possíveis. As 60 cópias têm só 12 origens. Não foram escolhidas por score,
nem reutilizadas para calibrar limiar. Extração de descritores e hashes:
149,31 s; pares reais: 10,862 s; cópias artificiais: 52,864 s. Isso é
tempo nesta máquina cloud, uma execução, não latência do PC do usuário.
A normalização e escrita temporária dos PNGs também fazem parte da medição.

## O único candidato real era uma coincidência de legenda

O par fora da galeria tem créditos e evento de fonte iguais, nomes
nominais distintos e nenhum elo de bytes/localizador/grupo de duplicata
declarado. Em inspeção visual preliminar, as imagens apresentam peixes,
orientações, fundo e legendas distintas, mas formato de legenda muito
parecido. Os textos impressos são exemplos concretos de atalho visual.
Não confirmamos identidade taxonômica nem independência de indivíduos.

O diagnóstico posterior foi feito com a região de texto observada
(15% inferior, coordenadas normalizadas `0 .85 1 1` em ambas as imagens)
declarada antes de repetir o pareamento. Resultado da correspondência
original: 30 mútuos, 22 inliers, fração 0,7333, cobertura de cerca de
1,99% e 1,97% das duas vistas. **22/22 centros de inliers estavam na
região inferior de ambas as imagens**. Ao neutralizar/excluir o texto
e o suporte de descritores próximos à sua borda com a máscara já
implementada no Finder, nenhum candidato permaneceu. Reproduzimos a
contagem preliminar com o novo diagnóstico de região, que não exporta
coordenadas de pontos. A verificação do pin incorreto foi bloqueada
(exit 2, sem resultado).

Não tratar essa análise como nova decisão definitiva de duplicata
(dados privados, uma revisão visual e confirmação computacional da
localização do suporte). A hipótese de correspondência do peixe é
enfraquecida, e o candidato permanece documentado para revisão;
não removemos, unimos ou mudamos nenhum original, rótulo ou partição.

## Decisão técnica

Manter a triagem por hash global transformado (custo baixo, captura
espelhos e rotações) e aplicar geometria como triagem complementar de
todos os pares dentro de orçamento explícito, antes de congelar um
benchmark. Em particular, não exigir similaridade do hash para chegar à
geometria: aqui ela recuperou 21 cópias artificiais recortadas que os
hashes não sinalizaram. Não eliminar candidatos automaticamente:
inspecionar a região de suporte e repetir com exclusões **documentadas**,
por imagem, quando houver moldura/legenda/marca. Isso é melhor que
excluir cegamente o rodapé de todas as fotos (pode apagar nadadeiras ou
peixes pequenos) ou aceitar correspondências sem verificar de onde vêm.
Não vale usar um encoder de espécie mais caro para decidir cópia
digital, nem usar rótulo para excluir pares. OCR automático pode ajudar
depois, mas não dispensa a verificação de região.

O ganho é proteger a futura comparação independente de vazamento
por cópias e de coincidências causadas por texto. Não altera nem
substitui a meta de identificação de espécie ≥80% em teste científico
independente; **ainda não existe esse teste validado**.

## Reproduzir localmente

Com a instalação existente da extensão `geometry`, o primeiro script
escreve apenas a lista privada de candidatos na raiz privada (arquivo
novo) e imprime o agregado. Defina `REGISTRY_SHA` e `HOLDS_SHA` com os
pins previamente verificados do snapshot; não confie em um checksum
calculado de um arquivo ainda não verificado. Para a segunda consulta,
defina `CANDIDATES_SHA` com o pin recém registrado da lista privada.

```bash
PYTHONPATH=src python experiments/fish_geometry_copy_compare.py \
  --private-root /caminho/privado \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA" \
  --private-candidates copy-geometry-candidates.json
```

Depois de inspecionar um par e declarar as regiões respectivas, o
diagnóstico separado não precisa reprocessar as demais fotos:

```bash
PYTHONPATH=src python experiments/fish_geometry_region_diagnostic.py \
  --private-root /caminho/privado \
  --registry registry16.json --registry-sha256 "$REGISTRY_SHA" \
  --holds rights-hold-registry16.json --holds-sha256 "$HOLDS_SHA" \
  --candidates copy-geometry-candidates.json --candidates-sha256 "$CANDIDATES_SHA" \
  --ordinal 1 --first-region 0 .85 1 1 --second-region 0 .85 1 1
```

O [agregado de comparação](ACANTHURUS_BR_COPY_GEOMETRY_DEV_AGGREGATE.json)
e o [agregado regional](ACANTHURUS_BR_COPY_REGION_DIAGNOSTIC_DEV_AGGREGATE.json)
não contêm localizadores, coordenadas de pontos, nomes de autores ou
IDs dos ativos. Os originais continuam com direitos/atribuição por
ativo na custódia privada.
