# Acanthurus: auditoria de mídias do SiBBr e origem dos registros

02/01/2027. Comparação de três rotas de aquisição: busca livre indexada
(fácil, inclui conceitos de gênero), ficha taxonômica (uma imagem
representativa, sem comprovar independência), e consulta exata do índice
com resolução de origem (mais rastreável). Foi escolhida a terceira para
triagem, sem baixar fotos. A existência de uma coleção de registros
nacional não garante uma coleção fotográfica independente.

## Método

[Plano congelado](ACANTHURUS_BR_SIBBR_METADATA_PLAN.txt) SHA-256
6a50cd0b8b66bdb4ebdb68825c40a1e8ffdd1bb6110b3129909a522789ea0700.
Os módulos SiBBr constam da [lista oficial Living Atlases/GBIF](https://living-atlases.gbif.org/participants/sibbr/).
A [busca BIE](https://bie-webservice.sibbr.gov.br/bie-index/search)
confirmou três conceitos aceitos no rank species (QT9, H3H4, 9VSB).
[API pública Biocache](https://biocache-service.sibbr.gov.br/biocache-service/occurrences/search),
consultas exatas `taxonConceptID` com GUID e `scientificName` com autoria,
facet `multimedia` e filtro `fq=multimedia:Image`, páginas de 100 com
ordenação pelo campo `id` ascendente e descendente. Ambas as consultas
retornaram o mesmo conjunto de UUIDs para cada espécie, sem duplicatas
ou mistura de táxons. Uma tentativa preliminar de ordenar por `uuid`
retornou HTTP400 (campo não indexado); substituída pelo campo `id`,
testado na API. A busca livre de *bahianus* deu 1.424 resultados em vez
de 1.394 do conceito exato (incluía registros classificados como gênero).
O [código](../../experiments/acanthurus_br_sibbr_media.py) verifica
completude, resolve o identificador original quando consistente e compara
licenças individuais no iNaturalist, sem transferir pixels.

## Resultado em metadados

| Espécie | Ocorrências SiBBr | Com Image | Links de imagens únicos (SiBBr) | Originais iNat | Originais também GBIF | Originais no filtro costeiro direto iNat |
|---|---:|---:|---:|---:|---:|---:|
| bahianus | 1.394 | 54 | 90 | 54 | 54 | 16 |
| chirurgus | 2.714 | 98 | 137 | 98 | 98 | 43 |
| coeruleus | 1.648 | 158 | 285 | 158 | 157 | 41 |
| Total | 5.756 | 310 | 512 | 310 | 309 | 100 |

Todos os 310 registros declaravam Brasil e HUMAN_OBSERVATION, em três
recursos do iNaturalist Brasil (dr1534 BY, dr1535 CC0 e dr1536 BY-NC).
Nenhum deles era de um acervo de espécimes ou outro fornecedor.
Os 310 identificadores de origem foram resolvidos e a API iNaturalist
retornou os 310 registros originais. O confronto usou o [dataset GBIF iNat
RG](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
com country=BR e mediaType=StillImage, e a [API primária iNat](https://api.inaturalist.org/v1/observations)
com os filtros de pesquisa/licença individual e retângulo da
[auditoria ZEE](ACANTHURUS_BR_EEZ_METADATA_20270102.pt-BR.md).
O total atual do GBIF iNat foi 66/109/162. Mesmo considerando a
observação de *coeruleus* não encontrada no GBIF, zero novos registros
com metadados estritos e fotos permissivas surgiram fora dos dois
levantamentos. Os 512 links não são 512 fotografias novas e não
certificam pixels, identidade, direitos ou independência.

### Licença de registro versus licença fotográfica

| Espécie | Registros CC BY/CC0 no índice | Registros BY-NC no índice | BY-NC com foto individual permissiva na fonte atual | BY/CC0 sem foto permissiva na fonte atual | Originais com metadados estritos atuais |
|---|---:|---:|---:|---:|---:|
| bahianus | 15 | 39 | 7 | 6 | 16 |
| chirurgus | 43 | 55 | 3 | 2 | 44 |
| coeruleus | 37 | 121 | 12 | 7 | 41 |

As 22 observações marcadas NC no índice mas com pelo menos uma foto
individual permissiva na fonte mostram que filtrar só a licença do
registro perde candidatos. Reciprocamente, 15 registros marcados BY/CC0
no índice não tinham foto individual permissiva na fonte atual; sua
licença agregada não comprova a permissão da imagem. Isso não demonstra
qual licença tinha cada foto no instante em que o índice foi criado.
A ficha BIE de cada espécie retornou uma imagem representativa, já
presente no respectivo conjunto Biocache (1/1), e nenhuma imagem
adicional no campo images; não somar ao conjunto.

## Decisão

Consultar índices nacionais é útil para localizar proveniência, mas
a fonte original é preferível para verificar cada foto. Não duplicar
a coleção: 309/310 observações já no GBIF, e nenhuma fonte independente
nem ampliação estrita demonstrada. Manter Acanthurus, modalidade
separada, necessidade de exemplares de origem independente, e ausência
de resultado de acurácia brasileira. Sem treino, pixels, publicação
de UUIDs, identificadores de observações ou coordenadas.
[Resultado agregado](ACANTHURUS_BR_SIBBR_MEDIA_AGGREGATE.json).
