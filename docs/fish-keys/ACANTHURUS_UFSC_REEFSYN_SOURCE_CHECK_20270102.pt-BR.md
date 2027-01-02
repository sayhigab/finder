# Acanthurus: guia catarinense e censos não são banco fotográfico

02/01/2027. Retomada direta do piloto brasileiro após o
[controle AFSC negativo](AFSC_TRAWL_PRESENCE_STRESS_20270102.pt-BR.md).
Três vias comparadas: guia institucional ilustrado, registros de
monitoramento GBIF e figuras de artigos com licença individual. Guia e
censos têm valor taxonômico/contextual, mas não produzem a coorte
fotográfica independente. Artigos continuam prioritários quando houver
identidade visual, direitos e vínculo verificável; não repetir
[Schmid](ACANTHURUS_BR_SCHMID_SOURCE_DEV_20261231.pt-BR.md) (conflito de
painel 16a/b), [DeepScan](ACANTHURUS_BR_DEEPSCAN_METADATA.pt-BR.md)
(derivado de iNaturalist) ou [EcoRegistros](ACANTHURUS_BR_FIELD_SOURCE_AUDIT.pt-BR.md)
(sem direitos individuais). Não contatar autores.

## Guia UFSC: nova pista documental, sem licença de imagem

Lindner, A. (org.), *Vida marinha de Santa Catarina*, Editora UFSC,
2014, ISBN 9788532806000. [PDF público](https://biodiversidade.ufsc.br/ebook/Livro_Web.pdf),
HTTP 200, 10.980.348 bytes, SHA256
704b6c2f2d442b1b091f04afff69a9b49b068588d6994aedcb6b88531d94c7fc.
Leitura textual e releitura das quatro páginas designadas em extração
separada (sem extrair/renderizar fotografias). Direitos na página PDF 4:
copyright editorial e créditos fotográficos distintos, sem licença
individual permissiva constatada. Página PDF 11 explica que asterisco
marca imagem capturada fora de SC. Página impressa 79 (PDF 81) e índice
PDF 118 coincidem nos três nomes e marcam dois com asterisco:
* *A. chirurgus*, sem asterisco, crédito Anderson Antônio Batista.
* *A. bahianus*, asterisco, mesmo crédito, não fotografado em SC.
* *A. coeruleus*, asterisco, juvenil, crédito Sergio Ricardo Floeter,
  não fotografado em SC.

Não atribuir país exato às duas fotografias marcadas, nem data,
indivíduo, voucher ou independência entre registros sem metadados.
Três posições de foto documental, **zero fotos elegíveis**. Não
interpretar copyright em livro acessível como autorização de treino,
nem as fotografias fora de SC como prova de ocorrência independente
local. Nenhuma imagem incorporada.

## Conferência de registros, sem pixels

API [GBIF espécie](https://api.gbif.org/v1/species/5209181) confirmou
5209181, 5209174, 5209188 como nomes aceitos dos três alvos. Consulta
por datasetKey e taxonKey específicos, limit=0, com e sem
mediaType=StillImage; HTTP 200. Uma primeira tentativa de match por
gênero retornou Animalia, descartada: não inferir gênero pelo resultado
aproximado. Contagens por fonte, não indivíduos ou coortes únicas.

| Dataset GBIF | bahianus | chirurgus | coeruleus | Ocorrências com StillImage nos três |
|---|---:|---:|---:|---:|
| [Ilhas oceânicas](https://www.gbif.org/dataset/08a6f25f-3517-4452-9bf5-799d3a8d9e44), CC BY-NC | 827 | 2098 | 1166 | 0 |
| [ReefSYN X, Alcatrazes](https://www.gbif.org/dataset/12e25d6a-93e2-4478-a64a-4ccacc68ccda), CC BY | 31 | 167 | 0 | 0 |
| [PELD ABRS bentos](https://www.gbif.org/dataset/a8c87066-094f-44b1-9eb9-1f8e9394da01), CC BY-NC | 0 | 0 | 0 | 0 |
| [ReefSYN II, Abrolhos](https://www.gbif.org/dataset/c2bf53e6-dd29-4d6e-b3d0-32de38b8f307) | 3941 | 3917 | 4102 | 0 |
| [ReefSYN I, província brasileira](https://www.gbif.org/dataset/2e48d298-76bf-40c4-bb7a-af01508498fd) | 1607 | 1965 | 1052 | 0 |

A consulta sem filtro de mídia contém 20.873 ocorrências somadas,
possíveis duplicações entre compilações. Zero registros-alvo com
StillImage nessas cinco fontes na API nesta data; não equivale a
inexistência de imagens em acervos não publicados. O PELD ABRS é de
monitoramento bentônico, não inventário de fotos de peixe. O dataset
FDD (já auditado) tem 165 eventos, 2.735 ocorrências e nenhuma extensão
de mídia; tentativa de acesso ao arquivo público retornou 403,
sem contornar. Tese UESC (já auditada) agora HTTP 503, não contornar.
Sem nova foto elegível ou conjunto independente. Nenhum contato,
reextração, treino ou alteração da meta científica.
