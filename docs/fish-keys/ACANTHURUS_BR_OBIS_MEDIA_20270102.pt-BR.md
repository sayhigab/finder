# Acanthurus: campo de mídia no OBIS Brasil

02/01/2027. Após consultar iNaturalist/GBIF e o filtro ZEE,
[manual oficial OBIS](https://manual.obis.org/other_data_types.html)
indica que a mídia pode estar em `associatedMedia` das ocorrências;
as extensões de multimídia não são processadas atualmente. Portanto
a via merece verificação específica, não presumir que todo censo
publicado em OBIS possui material visual.

[API oficial v3](https://api.obis.org/), esquema `obis_v3.yml`,
endpoint /area retornou 799 áreas, incluindo ID interno 26
(Brazil: all), 25 (Brazil), 27 (Brazil: Trindade). Uma consulta
inicial de areaid=8464 devolveu 0, mas era o identificador externo
Marine Regions, não o ID OBIS; descartada como erro de parâmetro.
Usado areaid=26, AphiaIDs 159578,159580,159581; size=1000, after=UUID,
somente campos necessários de identidade literal, linked media,
dataset e licença. Total anunciado constante, todos os IDs únicos,
sem acessar coordenadas ou mídia, sem guardar ocorrências brutas.
[Script de reprodução](../../experiments/acanthurus_br_obis_media.py);
[agregado](ACANTHURUS_BR_OBIS_MEDIA_AGGREGATE.json).

| Táxon | Ocorrências API | Páginas | Datasets distintos por alvo | associatedMedia não vazio |
|---|---:|---:|---:|---:|
| bahianus | 8.734 | 9 | 24 | 0 |
| chirurgus | 11.770 | 12 | 29 | 0 |
| coeruleus | 7.315 | 8 | 27 | 0 |

Total 27.819 ocorrências, não indivíduos ou fotos únicas; não somar
datasets das linhas como fontes independentes. Nenhuma divergência
nominal retornada e nenhum campo associado de mídia não vazio
nessa consulta. O resultado não demonstra que os locais, museus
ou pesquisadores não possuam imagens fora da API; o manual
também distingue metadados e extensões não processadas. Investigar
original de dataset apenas se houver pistas concretas de arquivos
publicados, não baixar censos inteiros nem tratar contagem como foto.
Olhar outros repositórios primários continua necessário; não relaxar
critério científico, nenhum exemplar novo elegível.
