# Acanthurus: busca por mídia aberta no Smithsonian

02/01/2027. Investigação do acervo digital original, sem assumir que
os registros de exemplares sem mídia no GBIF sejam a totalidade do
material de um museu. Comparamos três métodos: busca web oficial
(HTTP403 nestas consultas, não interpretar como ausência); API
Open Access (requer uma chave, não solicitada); e catálogo Parquet
de mídia pública com links a metadados originais, que permite avaliar
proveniência sem pixels. Selecionamos o terceiro.

## Escopo

[Library Innovation Lab/Harvard, Smithsonian Open Access Archive](https://source.coop/harvard-lil/smithsonian-open-access),
espelho semanal do [Smithsonian Open Access](https://registry.opendata.aws/smithsonian-open-access/).
O catálogo Parquet lista registros ligados a arquivos do acervo
aberto, não todos os exemplares. A natureza de cada mídia deve ser
conferida no registro original, conforme as [políticas NMNH](https://naturalhistory.si.edu/research/nmnh-collections/museum-collections-policies).
O [README Smithsonian](https://github.com/Smithsonian/OpenAccess) documenta
os arquivos NDJSON particionados por unidade e hash.

[Plano prospectivo](ACANTHURUS_SMITHSONIAN_OPEN_ACCESS_PLAN.txt)
SHA 2555697af2b53691d6a064f4c2e596d9853d9dbf020bd7096c14e5edbe7bcccb.
[Parquet](https://data.source.coop/harvard-lil/smithsonian-open-access/search/metadata.parquet)
HTTP200, 115.850.748 bytes, Last-Modified 28/12/2026 06:35:33 UTC,
ETag a01b855479b75f0a151accab555b1a0f, SHA-256
929caf23fbd6c2a1c879b07510b9507818c2461e772355cb21f6fa1b31ff2d95.
Varredura das cinco colunas de metadados, 5.042.673 linhas em 42 grupos.
Busca ampla por palavra Acanthurus em títulos seguida de binômio exato
ou início do título com o binômio, sem supor sinônimos. Todos os 12
títulos de gênero eram da unidade NMNHFISHES.

## Resultado

| Alvo | Títulos candidatos com mídia |
|---|---:|
| *A. bahianus* | 0 |
| *A. chirurgus* | 0 |
| *A. coeruleus* | 2 |

Ambos os candidatos de *coeruleus* foram recuperados nas duas partições
originais do Smithsonian S3, 10.656.639 bytes no total, comparando
identificador, GUID, título, unidade, nome publicado e classificação.
Ambos têm coleta no Haiti em 22/04/1930, mesma baía e expedição; um
registro de preparação em poliéster e outro lote de três exemplares.
Ambos apontam à **mesma mídia individual CC0**, e o nome do arquivo
tem prefixo de numeração RAD, compatível com registro radiográfico,
não fotografia lateral confirmada. Não foram abertos pixels para
confirmar modalidade. Os dois registros não são duas imagens, nem
eventos independentes. Zero origem brasileira explicitamente
documentada nos candidatos.

Resultado reproduzido pelo [script](../../experiments/acanthurus_smithsonian_open_media.py)
sobre o catálogo pinado e as partições originais pinadas (SHA no
[agregado](ACANTHURUS_SMITHSONIAN_OPEN_MEDIA_AGGREGATE.json)).
Nenhum registro brasileiro admitido. A consulta por título não
exclui imagens classificadas só por outro nome, material sem link
público ou direitos restritos. Não incluir material caribenho no
holdout brasileiro, nem inferir foto de peixe de um metadado Image.
Insumo público de grande volume não duplicado no repositório;
nenhuma foto, identificador individual ou coordenada publicada.
