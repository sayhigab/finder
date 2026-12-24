# Pré-verificação de metadados COCO Camera Traps

[English](COCO_CAMTRAP.md)

O Finder verifica um JSON local no [formato COCO Camera Traps](https://lila.science/coco-camera-traps)
sem abrir fotos ou executar modelos. É uma verificação limitada de
metadados, não uma validação completa do padrão COCO. A importação
local revisada é uma etapa separada, explicada abaixo.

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

## Importe um subconjunto local revisado

Use esta etapa apenas depois de confirmar que as fotos selecionadas
podem ser processadas, contêm animais (não pessoas) e correspondem à
categoria e à caixa de origem. Mantenha a base, o plano de divisão,
o CSV de revisão e as imagens em local privado. Além do plano completo
de divisão apresentado acima, prepare um CSV **revisado** com exatamente
estas colunas (IDs e caminhos ilustrativos):

```csv
image_id,image,category_id
sua-imagem-1,local/uma.jpg,3
sua-imagem-3,local/tres.png,3
```

O caminho é relativo à pasta de imagens que você informou, não ao
campo `file_name` dos metadados. O ID da categoria precisa coincidir
com a única anotação. A confirmação não autoriza acessar fotos sem
revisão ou sem permissão de uso.

```sh
finder-audit import-coco-camtrap --metadata runs/local/annotations.json --split-plan runs/private-splits.csv --image-map runs/reviewed.csv --image-root runs/local/photos --reviewed-local-images --output runs/cct-import
finder-audit scan --manifest runs/cct-import/dataset/manifest.csv --output runs/cct-scan
```

Esta versão inicial exige referência de arquivo única, local e sequência
conhecidos, exatamente uma anotação explicitamente por imagem
(`sequence_level_annotation: false`), categoria animal não vazia
confirmada, geometria dentro dos limites e dimensões declaradas iguais
às da foto decodificada. Sequências com local ambíguo são rejeitadas.
O Finder não promove escopo não especificado nem inventa IDs, mesmo
quando a descrição da base informa que ela é por imagem. Nomes comuns
de categorias não animais são barrados, mas o sistema não reconhece
pessoas nem confirma categorias por conta própria. Aceita JPEG e PNG
de quadro único sem transformação de orientação EXIF por padrão; não MPO ou vídeo.
Caminhos externos, links simbólicos, referências duplicadas, CSVs
malformados e seleções sem imagem de teste são rejeitados. Limites:
10 mil imagens, 64 MiB por arquivo, 40 milhões de pixels por foto e
2 GiB no total.

O manifesto privado usa nomes substitutos estáveis para local e sequência.
As caixas são arredondadas para fora até as bordas de pixels inteiros,
sem recorte. Os arquivos são copiados byte por byte, inclusive metadados
embutidos. Não publique fotos ou manifesto. O conjunto só é disponibilizado
se toda a seleção passar. `coco_import.json` e `run.json` registram hashes
e contagens agregadas de duplicatas por bytes e grupos compartilhados
entre partições. A divisão fornecida é preservada, sem correção
silenciosa. Execute `scan` antes de auditar o modelo.


### Suporte opcional ao quadro primário de MPO

Algumas câmeras registram um JPEG primário e uma miniatura menor,
explicitamente identificada, no mesmo arquivo MPO. Acrescente
`--allow-verified-primary-mpo` ao comando de importação CCT **somente**
depois de revisar os dois quadros preservados e confirmar categoria e
caixa no primário. O padrão continua JPEG/PNG de quadro único; a opção
não muda as regras de importação Camtrap DP.

O decodificador deve identificar exatamente dois quadros, um primário
Baseline MP Primary Image e uma miniatura VGA/Full HD identificada.
O primário precisa ter as dimensões declaradas. Ambos precisam ser
decodificados sem rotação EXIF, e a miniatura deve ser menor nas duas
dimensões. Estruturas ambíguas ou não suportadas são rejeitadas.
O Finder copia os bytes originais, incluindo a miniatura e metadados,
e usa o quadro zero nas análises de pixels. Isso não prova a correção
da anotação, que a miniatura representa a mesma cena ou que o arquivo
segue integralmente a especificação MPO. Mantenha os bytes privados.
O relatório registra a opção e a contagem por formato decodificado.

[Regressão com dados reais SWG](../experiments/SWG_MPO_RESULTS.md).
