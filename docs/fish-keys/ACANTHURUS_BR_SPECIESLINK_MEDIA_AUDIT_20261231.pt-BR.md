# Auditoria visual de mídia de acervos: speciesLink e MCZ

31/12/2026 UTC. Busca pública no [speciesLink](https://specieslink.net/search/),
nome científico `Acanthurus`, filtro de imagens (consulta exibida:
`scientificname:(Acanthurus) AND flags:(photo)`). A interface exibiu
31 imagens em 16 registros com imagens. A inspeção das miniaturas,
com abertura dos visualizadores de dois lotes, não encontrou nenhuma
fotografia de peixe:

| Mídia exibida | Arquivos | Decisão |
|---|---:|---|
| HU-Zoo, lotes 16389 e 16390, exibidos como *A. chirurgus* | 14 (6 + 8) | Insetos, partes anatômicas de insetos e etiquetas; vínculo incompatível |
| NHM | 17 | Digitalizações de livros de registro; não são imagens do indivíduo |

A exclusão dos 31 itens é **por mídia**, não uma rejeição da taxonomia
dos registros de ocorrência nem uma afirmação sobre o acervo físico.
Os nomes e números são os exibidos no índice; não se presume que
a sequência de imagens do livro identifique uma captura individual.

## Confronto com os registros originais

Os visualizadores associavam os arquivos aos lotes de ictiologia de
*A. chirurgus* na Bahia. Os números nas etiquetas das imagens, em
contraste, correspondiam a registros de entomologia. A consulta ao
catálogo original do Museum of Comparative Zoology (HTTP 200 para
as quatro páginas) confirma que o mesmo número existe em coleções
diferentes:

| Nº | Registro de ictiologia | Registro de entomologia |
|---|---|---|
| 16389 | [MCZ:Ich:16389](https://mczbase.mcz.harvard.edu/guid/MCZ:Ich:16389), *A. chirurgus*, Brasil | [MCZ:Ent:16389](https://mczbase.mcz.harvard.edu/guid/MCZ:Ent:16389), *Leptometria pacifica*, Equador; seis itens de mídia |
| 16390 | [MCZ:Ich:16390](https://mczbase.mcz.harvard.edu/guid/MCZ:Ich:16390), *A. chirurgus*, Brasil | [MCZ:Ent:16390](https://mczbase.mcz.harvard.edu/guid/MCZ:Ent:16390), *Leioproctus inca*, Peru; oito itens de mídia |

A [API de ocorrência GBIF](https://api.gbif.org/v1/occurrence/search?catalogNumber=16389&scientificName=Acanthurus%20chirurgus&limit=30)
retornou um registro MCZ de ictiologia para 16389
([GBIF 863119432](https://www.gbif.org/occurrence/863119432)),
e a consulta equivalente para 16390 retornou um registro
([GBIF 863119444](https://www.gbif.org/occurrence/863119444)).
Ambos têm coleção `Ich` e lista `media` vazia. A incompatibilidade é
corroborada pelo catálogo fonte, não apenas pelo aspecto das miniaturas.
Não foi estabelecida a causa técnica nem a instituição responsável
pelo vínculo incorreto. Não houve contato com curadores.

## Busca complementar

Consulta do [Openverse](https://api.openverse.org/v1/) com nomes
científicos exatos, categoria photograph, licenças BY/CC0/PDM.
Na consulta restrita à categoria, cinco resultados de *bahianus* eram
do mesmo fotógrafo e local nas Bahamas, com nome anterior à separação
de *tractus*. Sem iNaturalist como fonte de índice, *chirurgus* e
*tractus* retornaram zero; *coeruleus* retornou seis, cinco das Bahamas
do mesmo fotógrafo, e um espelho Flickr que remete ao iNaturalist.
São candidatos de índice, não indivíduos novos; nenhum comprovadamente
brasileiro e independente foi encontrado nessa busca restrita. Isso
complementa, não substitui, a consulta ampla prévia em
[entrecruzamento com Naturalis](ACANTHURUS_BR_NATURALIS_PREFLIGHT_20261231.pt-BR.md).

## Consequência operacional

Um índice científico e uma licença permissiva não bastam para
vincular a foto ao espécime. Para fontes de museu, conferir o GUID
completo, incluindo instituição e coleção, e o vínculo específico
entre mídia e registro, diretamente no catálogo original. Não
juntar por número de catálogo isolado; excluir scanners de livros,
etiquetas e partes incompatíveis do banco visual. Se a ligação não
for verificável, manter apenas candidato em metadados.

Nenhum arquivo bruto foi baixado ou publicado; somente inspeção
visual no navegador e consulta de metadados públicos. Nenhuma foto
admitida, nenhuma classe alterada, nenhuma validação ou acurácia
acrescentada. O resultado não mede a frequência desses problemas em
outros gêneros ou acervos e não generaliza desempenho de modelos.
