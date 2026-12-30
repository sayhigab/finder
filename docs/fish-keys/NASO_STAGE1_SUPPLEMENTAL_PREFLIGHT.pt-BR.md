# Finder — Naso, etapa 1: auditoria suplementar global de metadados (30/12/2026)

Complemento da [auditoria documental da etapa 1](NASO_STAGE1_METADATA_PREFLIGHT.pt-BR.md). Objetivo: localizar fotografias laterais controladas de indivíduos diferentes, com nomenclatura e direitos individuais verificáveis, em fontes distintas da série FDA. Esta busca não baixou imagens, não inspecionou pixels, não treinou modelos e não escolheu espécies a partir de métricas. A regra de entrada continua CC0, CC BY ou domínio público comprovado; licença de metadados ou de compilação não substitui licença da fotografia.

## GBIF — busca por bases de ocorrência adicionais

Consulta de distribuição: https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&mediaType=StillImage&facet=basisOfRecord&facetLimit=30&limit=0

12.591 ocorrências: 12.000 HUMAN_OBSERVATION, 346 PRESERVED_SPECIMEN (já auditadas), 165 MATERIAL_SAMPLE, 72 MACHINE_OBSERVATION, 4 OCCURRENCE, 3 OBSERVATION, 1 FOSSIL_SPECIMEN.

### BOLD / iBOL, MATERIAL_SAMPLE

Consulta completa: https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&mediaType=StillImage&basisOfRecord=MATERIAL_SAMPLE&limit=300
Publicador: https://api.gbif.org/v1/dataset/040c5662-da76-4782-a48e-cdea1892d14c ; DOI https://doi.org/10.15468/inygc6

Uma segunda consulta independente reproduziu 165 registros, 31 mídias laterais marcadas permissivas (21 BY 4.0 e 10 No Rights Reserved) e 14 registros sem espécie normalizada. Dos 165 registros, 31 process IDs/URLs distintas possuem mídia explicitamente intitulada Lateral e direitos marcados como CC BY 4.0 (21) ou No Rights Reserved (10). Não são 31 indivíduos confirmados. Metadados por mídia publicados por iBOL, mas portal BOLD v5 respondeu HTTP 403 e v4 offline; ainda não foi possível verificar a origem anexada, os direitos canônicos da expressão No Rights Reserved e as condições fotográficas.

Problema taxonômico: 14 registros ficam sem espécie normalizada no GBIF, todos associados ao BIN BOLD:AAA8635. As identificações originais incluem 13 N. lituratus (CC BY) e uma N. elegans (No Rights Reserved). Portanto, não se pode definir uma classe apenas por BIN; excluir estes 14 até resolução independente. Um registro adicional aparece N. brevirostris normalizado, mas sua identificação original é apenas Naso; excluir para espécie. Exemplos de verbatim: https://api.gbif.org/v1/occurrence/2251563282/verbatim e https://api.gbif.org/v1/occurrence/2251337300/verbatim .

Sobram 16 candidatos com rótulos exatos concordantes, separados por direitos:
- 8 CC BY 4.0 literal: N. brevirostris 3, N. vlamingii 2, N. annulatus 1, N. unicornis 1, N. hexacanthus 1. Destes, somente três têm número de voucher institucional explícito (um indivíduo de cada: annulatus, vlamingii, brevirostris). Os outros cinco têm process IDs distintos, não prova de fotografias de indivíduos independentes nem de conservação de voucher.
- 8 No Rights Reserved: N. unicornis 5, N. brevirostris 2, N. hexacanthus 1. Todos têm números de catálogo e identificação atribuída, mas esta expressão não foi confirmada em licença canônica ou declaração original de renúncia; manter em quarentena.

Grupos amostrais: campanhas australianas LIFS/LIFSA, setembro de 2008; Reunion SBF, 2007–2008; Tanzania TZAIB/TZAIC, 2005–2006. Identidade de fotógrafo e condições de captura faltam na maioria dos registros. Não tratar campanhas como observações independentes sem auditoria, nem considerar cópias de outros acervos como dados novos.

Consulta HUMAN_OBSERVATION por publicador: https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&mediaType=StillImage&basisOfRecord=HUMAN_OBSERVATION&facet=datasetKey&facetLimit=100&limit=0

11.885 iNaturalist research-grade; 41 Southern African aquatic biodiversity; 32 Observation.org; 27 NABU; 14 Earth Guardians; 1 Coral Reef Network. Os conjuntos de observações não são automaticamente fotos controladas.
Os 41 registros SAIAB foram auditados individualmente por metadados em https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&mediaType=StillImage&datasetKey=1aaec653-c71c-4695-9b6e-0e26214dd817&basisOfRecord=HUMAN_OBSERVATION&limit=100 : todos marcados CC BY 4.0 por mídia, mas há pranchas ilustradas/compostas de livro (incluindo adulto e juvenil, cor derivada de foto subaquática), imagens in vivo, noturnas, muito escuras e duplicadas, além de títulos genéricos, estudo indeterminado e imagens sem espécime conservado explicitamente. Existe uma referência ao voucher ROM para N. lituratus, mas o domínio/pose e origem fotográfica não estão estabelecidos. Não há coorte controlada demonstrada. Considerar originais de SAIAB já auditados na primeira etapa para evitar duplicação. Observações restantes não constituem conjuntos controlados por metadados de base.

Em MACHINE_OBSERVATION, 72 registros (50 USNM, 18 NC-SA de outro conjunto, 4 NOAA sem direitos da imagem); há 13 mídias CC0 e 44 restritivas, não convertidas em fotos de espécime. Os registros OCCURRENCE (4) são proprietários do Australian Museum; OBSERVATION (3) sem licença confirmada. Não somar com os espécimes existentes sem deduplicação.

## Fish-AIR: 353 ARKs originais, não indivíduos

API consultada por cada uma das 21 espécies aceitas de WoRMS, com dataset=original. Exemplo: https://fishair.org/api/fish-images/?scientific_name=Naso%20unicornis&dataset=original&limit=100&page=1&per_page=100 ; estatísticas https://fishair.org/api/fish-images/stats/

353 ARKs originais distintos. Contagens: unicornis 62, lituratus 50, brevirostris 47, vlamingii 33, annulatus 31, tuberosus 20, thynnoides 18, brachycentron 13, hexacanthus 13, minor 12, tonganus 11, lopezi 10, reticulatus 8, caeruleacauda 6, caesius 6, elegans 5, fageni 3, maculatus 3, mcdadei 1, tergus 1, unicolor 0.

Direitos indicados na API: Usage Conditions 138, BY-NC 85, sem licença 60, BY 4.0 26, NC-SA 24, CC0 1.0 8, BY 4, NC-ND 4, CC0 3, BY-SA 1. Das 41 entradas marcadas permissivas, 26 são NHMUK/GBIF; 8 CC0 1.0 são USNM 6 e YPM 2 via GBIF; 4 CC BY são MNHN via iDigBio e correspondem a 3 vouchers já localizados no GBIF; das 3 CC0, uma é CAS 113663-p já localizada. As demais duas são conflitos de licença, ambas excluídas:
- Nabre_u0.gif (FishBase/Cada), Fish-AIR marca CC0, mas fonte atribui CC BY-NC 4.0 e é ilustração GIF. Original: https://www.fishbase.se/photos/PicturesSummary.php?SortBy=genus&personnel=7&showAll=yes&what=collab_pic
- Naret_u2.jpg (FishBase/Modder), Fish-AIR marca CC0, mas fonte atribui CC BY-NC 4.0. Original: https://fishbase.se/photos/PicturesSummary.php?SortBy=genus&personnel=2152&showAll=yes&what=collab_pic

Os 39 demais candidatos são de acervos já identificados; não somá-los como novos. A compilação Fish-AIR possui limitações próprias; consultar os originais.

## Outros conjuntos e coleções

- CSIRO ANFC Fishmap, 18 resultados de Naso: https://www.cmar.csiro.au/caab/collection_images.cfm?image_set=FISHMAP&genus=Naso . Todos os 18 relatórios taxonômicos individuais foram verificados por HTML: todos CC BY-NC-SA. Exemplos: https://www.cmar.csiro.au/caab/taxon_report.cfm?caab_code=37437003 , https://www.cmar.csiro.au/caab/taxon_report.cfm?caab_code=37437031 . Acervo tem fotos geralmente feitas com exemplares frescos (https://www.cmar.csiro.au/anfc/photos.html), mas não atende esta política. ALA também explicita CC BY-NC-SA 3.0 para o acervo. A coleção nova https://data.csiro.au/collection/csiro:66002 descreve imagens de espécimes, não comprovou candidatos Naso/condição fresca/direitos individuais. A declaração CC BY de ScienceImage não deve ser extrapolada a outros acervos CSIRO.
- Ifremer dataset https://doi.org/10.17882/86537 , CC BY 4.0 confirmado no https://api.datacite.org/dois/10.17882/86537 . Metadados públicos de três referências Naso em Commons: hexacanthus Ifremer 00761-87347, elegans 00761-87346, tuberosus 00761-87348. Recorte/original não são independentes. Portal SEANOE original https://www.seanoe.org/data/00753/86537/ respondeu 503 na tentativa direta, não baixado arquivo integral. Sem voucher ou agrupamento confirmado, não computar como independentes.
- Madagascar 2025 https://www.mdpi.com/1424-2818/17/7/495 : Table 2 lista N. annulatus 7, N. brevirostris 17, N. elegans 1, N. unicornis 3 amostras COI. Fotos mencionadas não equivalem a 28 fotos laterais individuais disponíveis sob licença permissiva. O artigo também discute BIN compartilhado AAA8635.
- North Luzon 2025 https://doi.org/10.1038/s41597-025-05758-3 : suplementos com fotos frescas de vouchers; licença do artigo NC-ND, sem permissão autônoma confirmada das fotografias. Excluir.
- FishNet on-board https://www.fishnet.ai/download : CC BY-SA, fora da política. FishNet ICCV 2023 https://github.com/faixan-khan/FishNet : imagens taxonômicas da web, sem individuação/licença/condição original comprovadas para este recorte. Não é fonte de treinamento verificada.
- FishPix explicitamente NC; Taiwan BRMAS NC; iDigBio v2/search/records e media responderam HTTP 410. FathomNet, Fish4Knowledge e deepscan-dataset de iNaturalist não pertencem ao domínio controlado. Acervos inacessíveis permanecem não avaliados, não evidência de zero existência.

## Conclusão

A série FDA continua sendo o conjunto com direitos, arquivos individuais e correspondência voucher/rótulo mais bem comprovados (32 numa única origem documental, no máximo quatro por espécie). O BOLD/iBOL é a pista suplementar mais concreta, com oito candidatos laterais CC BY 4.0 de rótulo concordante, dos quais três com voucher explícito, e oito adicionais pendentes de direitos. Não há confirmação de pixels, domínio controlado ou independência amostral cruzada. As contagens agregadas não podem ser adicionadas indiscriminadamente. A busca global não estabeleceu uma coorte de pelo menos 50 indivíduos independentes de uma única espécie em várias fontes, muito menos classes balanceadas com validação por fonte. Consequência: não liberar treinamento/benchmark/classificação, não alterar classes com base em resultados e não confundir preservados, fotos frescas e fotos subaquáticas. A possibilidade adequada permanece auditoria visual anatômica exploratória cega com a série FDA já licenciada, e verificação de metadados/indivíduos adicionais antes de qualquer desenho quantitativo.
