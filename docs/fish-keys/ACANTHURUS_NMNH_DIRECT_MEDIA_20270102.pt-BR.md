# Acanthurus: catálogo original de peixes do Smithsonian NMNH

02/01/2027. Comparação entre GBIF, espelho [Smithsonian Open Access
por Harvard](ACANTHURUS_SMITHSONIAN_OPEN_MEDIA_20270102.pt-BR.md) e
[catálogo original NMNH Fishes](https://collections.nmnh.si.edu/search/fishes/).
O primeiro agrega ocorrências; o segundo contém registros ligados a
arquivos abertos; o terceiro também permite consultar metadados de
mídia com direitos condicionados. Escolhemos o terceiro para verificar
a lacuna de cobertura a partir da fonte institucional. A própria
instituição alerta na página que o catálogo digital não é completo e
que a indexação geográfica pode ter imprecisões. Não presumir que ausência
de mídia na interface signifique ausência no acervo físico.

## Método

[Plano prospectivo](ACANTHURUS_NMNH_DIRECT_MEDIA_PLAN.txt), SHA-256
818cca387cf67014b44e382961decc68e2d111418228d3188bd1ee2c07e88d6a,
[código](../../experiments/acanthurus_nmnh_direct_media.py).
A página documenta `?qn=acanthurus+bahianus` e
`?q=qn+acanthurus+bahianus+io+1`, substituindo a espécie.
Os scripts públicos da interface (search-fishes.js e common.js) usam
search.php POST de consulta com qtype 12, action 1 e 3 (paginação),
mapeando qn para ideqn e io para issoi. Não acessar pixels.
Uma tentativa paralela e uma repetição de paginação tiveram contagem
instável; descartadas, não tratadas como zero. As consultas seriais
bem-sucedidas incluíram busca geral sem e com io=1 e busca qn ordenada
por número de catálogo, com igualdade dos conjuntos de IDs e dos
campos de táxon e país. Limite de 500 por táxon, páginas de 100.
O filtro nominal inclui uma ocorrência marcada cf., mantida à parte.

## Resultados

| Nome consultado | Resultados | Nome literal | País Brasil explícito, literal | io=1 | Links de mídia | Mídias únicas |
|---|---:|---:|---:|---:|---:|---:|
| bahianus | 197 | 196 | 4 | 9 | 9 | 8 |
| chirurgus | 143 | 143 | 9 | 10 | 11 | 11 |
| coeruleus | 153 | 153 | 4 | 11 | 11 | 9 |
| Total | 493 | 492 | 17 | 30 | 31 | 28 |

Nenhum dos 17 registros com nome literal e país Brasil tinha mulmm
nem foi retornado pelo filtro io=1. Os 30 registros com io=1 eram de
outros países (24) ou sem país explícito (6); nome de espécie não
confirma conceito taxonômico moderno, especialmente bahianus nominal
no Caribe. Entre os 28 IDs de mídia únicos, não houve compartilhamento
entre espécies. Títulos e descrições indicavam 19 fotografias
laterais (todas Not determined), 7 radiografias (6 Usage conditions apply
e uma CC0) e 2 slides (Usage conditions apply). A única mídia CC0 é
a radiografia vinculada a dois registros haitianos de *coeruleus*,
compatível com a auditoria do espelho público; não são duas fotos.
Nenhuma das 19 fotografias laterais tinha licença permissiva
individual confirmada. Nenhuma foi aberta ou considerada elegível.
Os 6 registros sem país explícito têm títulos RAD ou slide, não
fotografia lateral explicitamente descrita. Não usar país presumido.

Também havia 44 registros com mulmm fora do filtro io=1
(24/7/13 por espécie). Seus 99 links tinham títulos de **notas de
campo**, todos com tipo image e licença Not determined. Assim,
contar todos os registros com um objeto de mídia como fotos de
peixes inflaria o conjunto; o filtro da interface não corresponde
a todos os documentos digitalizados.

## Decisão

O acesso direto demonstrou que o espelho aberto não representa
todas as mídias do catálogo original, mas não recuperou fotos
brasileiras adicionais com proveniência e direitos. A consulta
não garante ausência de acervo ainda não indexado. A
[política de coleções NMNH](https://naturalhistory.si.edu/research/nmnh-collections/museum-collections-policies)
exige considerar as condições de uso dos itens individuais;
Not determined e Usage conditions apply não equivalem a permissão.
Não publicar registros individuais, coordenadas, IDs ou mídia; não
contactar terceiros, não promover modelo. [Agregado](ACANTHURUS_NMNH_DIRECT_MEDIA_AGGREGATE.json).
