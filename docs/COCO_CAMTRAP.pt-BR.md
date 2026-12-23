# Pré-verificação de metadados COCO Camera Traps

[English](COCO_CAMTRAP.md)

O Finder verifica um JSON local no [formato COCO Camera Traps](https://lila.science/coco-camera-traps)
sem abrir fotos ou executar modelos. É uma verificação limitada de
metadados, não uma validação completa do padrão COCO nem uma importação
de imagens.

```sh
finder-audit coco-camtrap --metadata runs/local/annotations.json --output runs/cct-preflight
```

São necessários os três conjuntos de registros (images, categories,
annotations), com limite de 64 MiB e 500 mil registros por conjunto.
O sistema verifica chaves e referências, contabiliza locais e sequências
ausentes, nomes de arquivos repetidos, escopo declarado da anotação
(imagem, sequência ou não especificado), múltiplas categorias e presença e geometria
das caixas declaradas. Também identifica divergências no total declarado
de quadros e índices dentro de uma sequência. IDs numéricos e textuais
são distintos. O nome do arquivo deve ser relativo, sem URL ou caminhos
absolutos. A geometria usa dimensões declaradas, não pixels. Um rótulo por
sequência não é transformado em rótulo de imagem. Nenhuma foto é aberta.

Para verificar uma divisão existente por imagem, informe um CSV privado
com exatamente as colunas `image_id,split`, uma linha para cada registro
de imagem. Exemplo meramente ilustrativo:

```csv
image_id,split
sua-imagem-1,train
sua-imagem-2,validation
sua-imagem-3,test
```

```sh
finder-audit coco-camtrap --metadata runs/local/annotations.json --split-plan runs/private-splits.csv --output runs/cct-split-preflight
```

A saída `coco_camtrap.json` contabiliza locais, sequências e referências
de arquivos que se repetem entre partições, além dos registros pertencentes
a sequências repartidas. IDs ausentes e partições vazias são contabilizados
separadamente; sem um plano, o diagnóstico é nulo. Nenhuma divisão é
gerada ou modificada. O `run.json` registra os hashes de entrada e saída.
Nenhum identificador bruto, nome de categoria, caminho ou foto é exportado.
Separar sequências ainda pode deixar os mesmos locais em partições
diferentes. Zero referência repetida não garante independência visual.
Registro de imagem não significa que a foto está disponível ou autorizada.

No [teste com a base Orinoquía](../experiments/ORINOQUIA_RESULTS.md),
o Finder verificou 112.221 registros de metadados sem baixar o acervo
de 72 GB de fotos. A divisão ilustrativa por ID individual repartiu
15.703 sequências, afetando 103.436 registros. Mantenha os CSVs da
divisão e metadados originais privados.

## Interprete a cobertura de classes sem inflar a amostra

O campo `annotation_support` separa todos os rótulos declarados dos
rótulos explicitamente por imagem, por sequência e de escopo não
especificado. Conta pares distintos de categoria com registro de
imagem, sequência ou local. Mostra mínimo, mediana e máximo de unidades
por categoria, quantas categorias não têm unidade conhecida e quantas
aparecem em apenas uma unidade. IDs ausentes não viram uma unidade
compartilhada. Não exporta nomes ou contagens por categoria. São
contagens de suporte declarado, não tamanhos de amostra independente.

Ao fornecer um plano, `split_coverage` mostra quantas categorias de
cada escopo não aparecem no treino do mesmo escopo. O Finder não
inventa observações nem garante uma divisão equilibrada. Diferenças
entre conjuntos de categorias declaradas por sequência nos registros
rotulados são alertas para revisão, não erros confirmados.

`complete_sequence_ordinal_conventions` diferencia sequências completas
com índices iniciados em zero, iniciados em um, outras convenções e
sequências não comparáveis. A checagem original baseada em zero
continua estrita, nenhum índice é alterado. O
[experimento com Snapshot Karoo](../experiments/KAROO_SEQUENCE_RESULTS.md)
mostra a importância dessa distinção e da cobertura por evento.

[Guia do relatório HTML](METADATA_REPORT.pt-BR.md)

## Verifique a geometria antes de revisar as fotos

`box_field_presence` continua informando quais campos existem. O novo
diagnóstico `box_geometry` classifica cada anotação em uma única situação:
sem caixa, campos conflitantes, coordenadas inválidas, fora dos limites,
dimensões inválidas, dimensões ausentes, limites normalizados válidos sem
dimensões ou geometria absoluta/normalizada válida com dimensões declaradas.
O formato usa `[x,y,largura,altura]` a partir do canto superior esquerdo.
Os valores precisam ser números finitos, as origens não podem ser negativas
e largura e altura devem ser positivas. Os limites normalizados não podem
passar de 1; os absolutos não podem exceder as dimensões inteiras positivas
declaradas. Dimensões ausentes (inclusive nulas) não são inventadas. Se
apenas um eixo absoluto tiver dimensão conhecida, ele será verificado.
Nenhuma caixa é recortada ou arredondada para pixels.

As contagens distinguem o escopo de anotação e os registros de imagem
com caixas dentro dos limites, inclusive os que têm escopo explícito por
imagem. Escopos ausentes e por sequência não viram rótulos por imagem.
A geometria não confirma o conteúdo das fotos, a qualidade dos rótulos
nem a autorização de uso.
