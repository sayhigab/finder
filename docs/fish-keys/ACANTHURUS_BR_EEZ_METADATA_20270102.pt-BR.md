# Acanthurus: varredura costeira além do filtro de país

02/01/2027. O [levantamento inicial](ACANTHURUS_BR_METADATA_PREFLIGHT.pt-BR.md)
advertia que o polígono de país do iNaturalist poderia excluir águas
brasileiras. Compararam-se três rotas: filtro de país da plataforma
(reprodutível, mas potencialmente incompleto), retângulo costeiro
(amplo, não comprova localização brasileira) e retângulo + polígono
marítimo com verificação de incerteza (melhor cobertura de prospecção,
sem relaxar qualidade). A terceira foi escolhida apenas para metadados.

## Desenho

[Plano](ACANTHURUS_BR_EEZ_METADATA_PLAN_20270102.txt) fixado antes de
consultar as observações; [script](../../experiments/acanthurus_br_eez_metadata.py).
**Fonte geográfica:** Flanders Marine Institute (2023),
Maritime Boundaries Geodatabase: Maritime Boundaries and Exclusive
Economic Zones (200NM), v12, [DOI 10.14284/632](https://doi.org/10.14284/632),
CC BY 4.0. [WFS oficial](https://geo.vliz.be/geoserver/MarineRegions/wfs),
camada MarineRegions:eez, filtro `sovereign1='Brazil'`, EPSG:4326,
retornou 2 feições válidas (MRGID 8464 e 8381, Trindade), 3.365.190
bytes; SHA-256 a2317e6432e05d1bdacbb6eb70af0122f6f1ff734724c0766e8d8da8a6b798c8.
Erro inicial de caixa alta do atributo resolvido com capabilities e atributo em minúsculas,
sem mudar escopo. O retângulo externo [-55,-36,-25,8] contém ambas as
feições. Não o usar como limite político ou georreferenciamento preciso.

[API oficial iNaturalist](https://api.inaturalist.org/v1/observations),
taxon IDs 1032318/121195/121196, research, captive=false, CC BY/CC0, todos os anos;
comparação por observação pública, não por foto ou indivíduo. Duas
consultas com ordenação ID crescente e decrescente: resultados
agregados comuns idênticos. Somente coordenadas públicas não
obscurecidas, e caixa conservadora de incerteza inteiramente dentro
da ZEE; a localização não prova que a imagem represente peixe no mar,
nem certifica fronteira jurídica. Os filtros individuais de foto
são preliminares; revisão da identidade e direitos continua exigida.

## Resultado

| Táxon | Filtro país | Retângulo | Fora do filtro país | Dentro da ZEE com incerteza e metadados estritos | Fotos permitidas nominais adicionais ao filtro |
|---|---:|---:|---:|---:|---:|
| bahianus | 19 | 19 | 0 | 0 | 0 |
| chirurgus | 46 | 52 | 6 | 5 | 13 |
| coeruleus | 39 | 42 | 3 | 1 | 9 |

104 observações do filtro de país são subconjunto das 113 do retângulo.
Três candidatos de retângulo cruzam o limite da ZEE segundo a margem de
incerteza e ficam excluídos. Seis observações adicionais, 22 IDs de
fotos individuais declaradas CC BY/CC0 e com atribuição, nenhuma
colisão de ID entre observações ou espécies. Cinco observações (21
fotos) datam de 2024 em diante; há só **três proxies observador-dia no
total**, um compartilhado entre as duas espécies. Não somar as três
proxies de chirurgus e uma de coeruleus como quatro independentes;
fotógrafos, dia e espécime não são equivalentes.

Cruzamento separado com a fonte [GBIF iNaturalist RG](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7)
usando country=BR, taxonKey 5209174/5209188 e mediaType=StillImage:
109/162 registros com URL de observação resolvida; **todos os seis
candidatos já constam dessas ocorrências GBIF**. Portanto não são
novas fontes nem registros que se possam somar aos 113 candidatos
já pesquisados no [intake](ACANTHURUS_BR_API_INTAKE_01.pt-BR.md).
O ganho é recuperar metadados marinhos que o filtro país omite,
não inventar novos exemplos. A triagem tampouco encontrou nenhuma
observação adicional para *A. bahianus*, gargalo prioritário.

[Agregado](ACANTHURUS_BR_EEZ_METADATA_AGGREGATE.json). Sem acessar pixels,
armazenar/publicar coordenadas ou IDs individuais, treinar,
promover rótulos, contactar terceiros ou declarar independência.
O insumo geográfico público pinado foi preservado separadamente.
