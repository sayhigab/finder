# Verificação experimental por geometria de imagens

[English](GEOMETRY.md)

O método por hashes é barato, mas perdeu cópias fortemente editadas no
[estudo Copydays](../experiments/COPYDAYS_RESULTS.md). O Finder oferece
uma busca espacial opcional, sem depender das candidatas dos hashes,
sem carregar modelo treinado e sem acessar a internet.

A [regressão geométrica Copydays](../experiments/COPYDAYS_GEOMETRY_RESULTS.md) encontrou 167/229 cópias rotuladas, contra 8/229 pela união dos hashes no mesmo conjunto já estudado. Não é uma validação independente nem estima a precisão em armadilhas fotográficas.

[Desafio independente Wellington](../experiments/WELLINGTON_GEOMETRY_RESULTS.md): a geometria encontrou 137/192 cópias com transformações conhecidas, contra 55/192 do dHash, mas retornou também 599 candidatas de outras imagens. Rodapés das câmeras confundiram a busca em uma pequena revisão provisória; não trate candidatas como duplicatas confirmadas.

## Instalação e execução

Na pasta do Finder, com o ambiente virtual ativado:

```sh
python -m pip install -e ".[geometry]"
finder-audit scan-geometry --manifest runs/my-dataset/manifest.csv --output runs/geometry
```

Use o manifesto padrão do Finder com caixas válidas; as caixas não
determinam quais regiões serão comparadas. As imagens devem estar locais.
A saída mantém as verificações de divisão do `scan` e gera
`scan.json`, `review.csv` e `run.json`. Os números de amostra referem-se
às linhas do manifesto a partir de 1, sem cabeçalho. A fila não contém
imagens, caminhos, pontos, descritores ou matrizes de transformação.
Os identificadores de grupo na análise de divisão podem ser sensíveis;
mantenha os resultados privados.

Por padrão, o comando compara até 10 mil pares de partições diferentes e
retorna até mil candidatas. Ajuste explicitamente os limites:

```sh
finder-audit scan-geometry --manifest runs/my-dataset/manifest.csv --max-pairs 100000 --max-matches 10000 --output runs/geometry-larger
```

Limites máximos: 2 mil imagens, 40 milhões de pixels por imagem antes do
redimensionamento, 100 mil pares e 100 mil candidatas. A saída informa
quantos pares existem, quantos foram processados, pares sem descritores,
imagens sem descritores, conclusão e motivo da interrupção. Um limite
atingido indica busca parcial, não prova de ausência de outros pares.
A detecção de pixels idênticos não depende de correspondência espacial.

## Exclua explicitamente marcas conhecidas da câmera

Se você verificou que a mesma faixa inferior de todas as fotos originais
contém data, temperatura ou logotipo da câmera, pode excluir essa região
da busca geométrica. Exemplo para excluir os 10% inferiores:

```sh
finder-audit scan-geometry --manifest runs/my-dataset/manifest.csv --exclude-region 0 0.9 1 1 --output runs/geometry-without-footer
```

As coordenadas `x0 y0 x1 y1` são normalizadas em relação à imagem bruta,
sem rotação automática. Repita a opção para até quatro retângulos; a soma
das áreas declaradas não pode exceder 50%, mesmo se houver sobreposição.
A mesma configuração vale para todas as imagens: revise a orientação
e a posição das marcas, especialmente se houver recortes ou rotações.
Não existe exclusão automática; sem a opção, a busca original na imagem
inteira é mantida.

A busca neutraliza os pixels excluídos em memória antes de redimensionar,
restringe os centros dos pontos SIFT e rejeita descritores próximos às
bordas da região (oito vezes o tamanho do ponto mais dois pixels da
imagem de trabalho). Essa margem é uma heurística, não uma prova de
ausência de efeitos na pirâmide de escalas. A área medida pode diferir
um pouco da área nominal por arredondamento. O relatório registra regiões,
área mínima/máxima e quantidade de pontos descartados; o run.json registra
a configuração. Nada modifica fotos, manifesto ou detecção de pixels
idênticos. Compare com uma busca sem exclusões: remover uma região pode
perder evidências legítimas e reduzir candidatas não comprova ausência
de vazamento.

Na [regressão pareada Wellington](../experiments/WELLINGTON_FOOTER_RESULTS.md), excluir os 10% inferiores removeu 495 candidatas de outras fontes entre locais e reteve 47 de 48 cópias conhecidas. O estudo reutilizou o conjunto que motivou a exclusão e apenas JPEGs redimensionados sem rotação; não é validação independente.

O [desafio independente de Nkhotakota](../experiments/MALAWI_FOOTER_RESULTS.md), no Malawi, aplicou a mesma máscara a 48 novas imagens de 12 locais: reduziu 1.504 candidatas a 53, preservando 47/48 cópias conhecidas. É evidência independente para rodapés de layout semelhante, não uma recomendação de exclusão geral.

## Revise as candidatas

Para comparar miniaturas lado a lado e baixar a fila completa, use a [página de revisão visual privada](VISUAL_REVIEW.pt-BR.md).

Edite a coluna `decision` para `duplicate` (duplicada), `distinct`
(distinta), `uncertain` (incerta) ou `unreviewed` (não revisada). Não
remova linhas nem altere os campos da candidata.

```sh
finder-audit review --scan runs/geometry/scan.json --review runs/geometry/review.csv --output runs/geometry-review
```

O comando confere a identidade e as medidas de cada par, sem editar ou
apagar nenhuma foto.

## Método e limites

O OpenCV extrai até 256 pontos SIFT por imagem em escala de cinza,
limitando o maior lado a 640 pixels. A orientação bruta é mantida, como
no scan por hashes. A correspondência recíproca por distância L2 usa razão
0,75 e pontos espacialmente distintos. A homografia por RANSAC (3 pixels)
exige ao menos oito correspondências consistentes, metade dos pares
recíprocos e um polígono convexo que cubra pelo menos 1% de cada imagem
redimensionada. A classificação prioriza a quantidade e proporção de
correspondências consistentes, não uma probabilidade calibrada de cópia.
Os parâmetros são heurísticos, não ajustados a um conjunto de fauna.

O método busca regiões planas compartilhadas. Fotos de animais diferentes
na mesma câmera podem ter fundo praticamente idêntico e aparecer como
candidatas. Estruturas repetitivas também confundem; regiões pequenas,
sem textura, muito alteradas ou não planas podem não ser encontradas.
A decisão humana continua necessária. O custo cresce com o número de
pares; resultados podem variar conforme a versão do OpenCV. Não trate
uma busca completa como garantia de que não existe vazamento.

Fontes: [Lowe (2004)](https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf)
e [documentação OpenCV](https://docs.opencv.org/4.x/d1/de0/tutorial_py_feature_homography.html).
Implementação própria sobre as APIs públicas do OpenCV.
