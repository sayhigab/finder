# Acanthurus — piloto prioritário da costa brasileira: pré-triagem documental

**Estado (30/12/2026):** gênero aprovado para o próximo piloto, sem seleção de arquivos de treino, imagens baixadas ou modelo treinado. A cobertura visa espécies da costa brasileira; não é uma regra geográfica de identificação. A etapa Naso fica preservada, sem reaproveitar rótulos, métricas ou partições. O motor visual, as ferramentas de auditoria e a hierarquia de abstenção por rank são reutilizáveis, mas exigem evidência específica para cada gênero.

## Escopo inicial e taxonomia

As três espécies comuns em águas brasileiras são *A. bahianus*, *A. chirurgus* e *A. coeruleus*, conforme [estudo de Acanthurus no Atlântico](https://pmc.ncbi.nlm.nih.gov/articles/PMC4146357/) e [checklist dos recifes rochosos de Santa Catarina](https://biotaxa.org/cl/article/view/11.4.1688). *A. monroviae* tem registros ocasionais fora da distribuição original no Brasil; deve ser considerado como possível confusão/fora do escopo, e não tratado como inexistente. *A. tractus* é um congener importante como controle: [Bernal & Rocha (2011)](https://mapress.com/zt/article/view/zootaxa.2905.1.5) separam o conceito atlântico noroeste do *A. bahianus* do Atlântico sul e central. A revisão de 2002 anterior à separação não deve sustentar rótulos atuais automaticamente.

Consulta exata ao [WoRMS REST](https://www.marinespecies.org/rest/AphiaRecordsByName/Acanthurus?like=false&marine_only=true) em 30/12/2026: gênero 125908 aceito; cinco nomes consultados são espécies aceitas. O [GBIF species match](https://api.gbif.org/v1/species/match?name=Acanthurus%20tractus&strict=true) retornou *tractus* como **sinônimo**, em conflito com WoRMS e a revisão. Quarentena de mapeamentos automáticos: uma informação de ocorrência agregada não soluciona esse conflito.

| Espécie | WoRMS AphiaID | GBIF usageKey / status | Papel prospectivo |
|---|---:|---|---|
| *A. bahianus* | 159578 | 5209181 / aceito | alvo brasileiro |
| *A. chirurgus* | 159580 | 5209174 / aceito | alvo brasileiro |
| *A. coeruleus* | 159581 | 5209188 / aceito | alvo brasileiro |
| *A. tractus* | 301914 | 5209182 / sinônimo | controle congener; conflito |
| *A. monroviae* | 126750 | 5209173 / aceito | controle congener; ocorrência ocasional |

## Evidência documental já existente no Finder

O [relatório KEY-1091](reports/KEY-1091.pt-BR.md) e a [revisão independente](reviews/KEY-1091.pt-BR.md) precedem este piloto. A inspeção local de `knowledge/KEY-1091-ACANTHURIDAE.jsonl` encontrou 74 linhas de evidência principal: 2 para *bahianus* (ambas de cor de margem de nadadeira, requerem nadadeiras estendidas), 17 *chirurgus* (3 lateral, 5 lateral estendida, 9 exame de espécime), 25 *coeruleus* (4 lateral, 11 lateral estendida, 10 exame de espécime), 30 *tractus* (3 lateral, 18 lateral estendida, 3 macro, 2 calibrada, 4 espécime). Há ainda 31 linhas históricas separadas, todas com `inference_eligible=false`. Essas contagens são de linhas bibliográficas, não de caracteres independentes, indivíduos ou resultados. Para *bahianus* sensu stricto, o conhecimento moderno aberto na chave é especialmente escasso. Não transferir contagens antigas nem afirmar que cores de margens resolvem todos os estágios ou iluminações.

Referência recente a aprofundar: [Yukimitsu et al. (2026), DOI 10.1590/1982-0224-2025-0166](https://www.scielo.br/j/ni/a/LH4f7w3kYXF5mmVqQq9nbqF/?lang=en), estudo ecomorfológico de Abrolhos publicado sob Creative Commons Attribution. Descreve 46 exemplares frescos coletados em 2016–2017 (16 *bahianus*, 16 *chirurgus*, 14 *coeruleus*) com dimensões de cabeça e boca, morfologia de alimentação, medidas calibradas e tecidos/estruturas de espécimes. Há referências a vouchers de confirmação em museu, não ligação de cada imagem a cada espécime. O texto informa disponibilidade de dados mediante solicitação ao autor; não demonstra um conjunto aberto de fotos, nem autorização de imagens ou dados individuais. Os dois primeiros suplementos não abriram na consulta; pendente revisão independente das fontes e condições de uso. Diferenças médias e LDA do estudo não são acurácia da identificação do Finder, tampouco limites diagnósticos universais. Dados morfométricos internos ou de abertura de boca não são observáveis em toda foto comum. Nenhum atributo novo promovido neste relatório.

## Pré-triagem iNaturalist, consulta real 30/12/2026

[Busca de local](https://api.inaturalist.org/v1/places/autocomplete?q=Brazil) confirma Brasil `place_id=6878`. Consultaram-se contagens por gênero (o homônimo *Macrobrachium acanthurus* foi explicitamente excluído) e, separadamente, três IDs exatos na API de observações: `quality_grade=research`, `captive=false`, `photo_license=cc0,cc-by`, `place_id=6878`, `per_page=100`. Verificação por `taxon.id` exato; os objetos de foto contavam somente `license_code` literalmente `cc-by` ou `cc0` e ID não nulo. Todos os 104 registros correspondentes foram retornados em três páginas, uma por espécie, coerentes com a consulta de contagem independente. Exemplo [consulta de A. bahianus](https://api.inaturalist.org/v1/observations?taxon_id=1032318&place_id=6878&quality_grade=research&captive=false&photo_license=cc0%2Ccc-by&per_page=100). Metadados vivos podem mudar. O polígono de lugar iNat pode excluir águas de interesse; não declarar inventário exaustivo nacional.

| Alvo / iNat ID | Obs BR | Fotos BY / CC0 distintas por ID | Observadores proxy | Células proxy 0,5° | Eventos proxy | Obs BR 2024+ | Fotos 2024+ | Eventos proxy 2024+ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| *bahianus* 1032318 | 19 | 36 / 0 | 9 | 9 | 14 | 9 | 15 | 7 |
| *chirurgus* 121195 | 46 | 65 / 0 | 14 | 10 | 30 | 32 | 50 | 19 |
| *coeruleus* 121196 | 39 | 57 / 3 | 13 | 8 | 25 | 24 | 37 | 14 |

104 observações; 161 IDs de foto únicos na união, nenhum ID compartilhado entre espécies nesta consulta. Não são 161 espécimes únicos. Eventos são combinações observador, data de observação e célula 0,5°, calculadas em memória sem armazenar coordenadas ou IDs individuais. Não distinguem capturas repetidas ou grupos biológicos de forma conclusiva; células podem conectar observadores e gêneros e as contagens por classe não devem ser somadas como independência global. Datas recentes são data de observação, não data de upload. Não houve divergência do `community_taxon_id` quando presente; esse sinal não implica especialista, qualidade anatômica, captura natural real ou licença juridicamente conferida. `captive=false` é apenas sinal de metadata. Ausência de ID repetido não exclui cópias sob outros IDs ou quase duplicatas. Nenhum pixel foi acessado. Cada fonte e arquivo exigem verificar direitos exatos, atribuição, rótulo, modalidade e grupos antes da seleção.

Consulta global com os mesmos filtros, mas sem `place_id`: *bahianus* 19, *chirurgus* 281, *coeruleus* 1242 observações. O gargalo de *bahianus* permanece mesmo fora do filtro brasileiro. O máximo de 14 eventos proxy inclui todo o período e não é suficiente para o protocolo anterior de treinamento + calibração + teste independente; apenas 7 recentes, antes de exclusões. A pesquisa futura deve demonstrar disponibilidade independente de fotos adicionais, em particular para essa espécie. Não reduzir meta de 80% top-1 em teste independente brasileiro para forçar treinamento. Nenhum rótulo é promovido a `model_eligible` nesta etapa.

## Outras fontes e duplicação de catálogos

[GBIF occurrence search](https://api.gbif.org/v1/occurrence/search?taxonKey=5209181&country=BR&mediaType=StillImage&limit=0&facet=datasetKey&facet=license): 67 ocorrências com indicação de imagem *bahianus*, 113 *chirurgus*, 163 *coeruleus*, das quais 65/109/162 do [dataset iNaturalist RG](https://www.gbif.org/dataset/50c9509d-22c7-4a22-a47d-8c48425ef4a7) (não adicionar à iNat). Restantes 2/4/1 do [NHM London Collection Specimens](https://www.gbif.org/dataset/7e380070-f762-11e1-a439-00145eb45e9a). Conferidos os sete objetos de mídia NHM: licença de mídia CC BY4, **todos páginas de registro de acesso zoológico**, não fotografias de peixe; zero candidato de imagem de indivíduo por essa fonte. A licença de ocorrência não é licença de mídia. A busca GBIF não encontrou ocorrências de imagem BR de *tractus* ou *monroviae*; não prova ausência natural. O GBIF sinaliza conflito de nome para *tractus* conforme acima.

Outras fontes auditadas, não adicionáveis automaticamente:

- [FDD Fernando de Noronha](https://ipt.pensoft.net/resource?r=fdd-reef-fish&request_locale=en&v=1.0): 165 eventos, 2.735 ocorrências por censos visuais em 2006; dados CC BY4, não banco de fotos de indivíduos.
- [ReefSYN](https://www.gbif.org/dataset/2e48d298-76bf-40c4-bb7a-af01508498fd) e [PELD-ILOC](https://www.gbif.org/dataset/9b8e2ace-d46a-4e0a-b346-b301880fc010): inventários/contagens por transectos, não rótulos de fotos.
- [WoRMS figura Bernal–Rocha](https://www.marinespecies.org/photogallery.php?album=698&pic=134846) e [Portal de Zoologia de Pernambuco](https://www.portal.zoo.bio.br/media558): indicação NC-SA, não admissão no conjunto permissivo. Wikimedia inclui espelhos de iNat (não aditivos), fotos em aquário, ilustração histórica e exemplares rotulados sob conceito pré-2011 posteriormente associados a *tractus*. Requer auditoria por arquivo, não estimar suporte independente pela categoria.

## Próximos passos

- Confirmar acervos abertos com exemplares identificados, fotos laterais calibradas ou fotos subaquáticas naturais, fonte e captura independente; qualquer dado externo de treino deve ter escopo explícito, e o teste brasileiro precisa permanecer independente.
- Revisar a nova fonte de Abrolhos diretamente duas vezes antes de promover fatos ou atributos; testar observabilidade e medidas de perfil em imagens controladas, distinguindo exame de espécime, métricas calibradas, cor e estágios ontogenéticos.
- Pré-registrar classes, controles e grupos antes de resultados; estudar *tractus*, *monroviae*, outras espécies de peixe e negativos sem peixe. Separar treino, calibração, teste e avaliação de atalhos de fundo. Imagens controladas e subaquáticas não misturadas como se fossem a mesma modalidade.
- Não escolher próximo gênero por desempenho observado nem inventar acerto, verdade de rótulo ou acurácia. Compartilhar apenas resultados agregados e referências; nenhuma imagem, dado pessoal ou localização individual publicado.

**Conclusão:** Acanthurus é o ponto de partida autorizado para a costa brasileira. Há base taxonômica e metadados iniciais concretos, mas ainda não um corpus independente e validado suficiente. A etapa Naso permanece separada e recuperável.
