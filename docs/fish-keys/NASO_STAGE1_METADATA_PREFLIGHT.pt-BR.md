# Finder — pré-viabilidade de imagens controladas de *Naso* (etapa 1)

**Data da consulta:** 30/12/2026 UTC (29/12/2026 no horário de Brasília).
**Escopo aprovado:** gênero *Naso*, primeiro imagens laterais de exemplares em condição controlada, depois fotografias subaquáticas de indivíduos vivos em campo. Os dois domínios serão validados separadamente.
**Estado:** pré-viabilidade documental e de licenças; nenhuma fotografia foi baixada ou inspecionada visualmente nesta etapa. Não houve treinamento, seleção final de classes, predição ou cálculo de desempenho.

## 1. Critérios e unidade de evidência

Aceitamos candidatos apenas com nome científico resolvido, referência ao exemplar ou outra identificação independente verificável e licença individual compatível com reutilização comercial (CC0, domínio público ou CC BY). A licença da descrição de uma coleção, da ocorrência agregada ou de artigo não é automaticamente a licença de uma fotografia. Não inferir vista lateral pelo tipo de mídia JPEG, URL, título da espécie ou existência de voucher. Uma imagem de registro de coleção, radiografia, etiqueta, tubo, desenho ou tecido não constitui fotografia externa de exemplar. Uma foto rasurada, recortada, repetida ou transformada não cria outro indivíduo ou evento.

Fotografia de espécime recém-coletado, fotografia de espécime preservado e fotografia de indivíduo cativo foram consideradas subdomínios diferentes. Efeitos de fixação, desidratação e artefatos de superfície/pigmento não podem ser tratados como caracteres diagnósticos do animal vivo. O ambiente controlado exige confirmação real da imagem e não é sinônimo de fotografia subaquática de campo que por acaso esteja em perfil.

O agrupamento mínimo é o espécime individual (voucher/ID), complementado por evento, fotógrafo/campanha e fonte. Lotação museológica com vários exemplares não autoriza contar cada um sem associá-lo à foto. Um índice atualizado de nomes aceitos não comprova a correção biológica de cada identificação histórica.

## 2. Busca exaustiva de metadados disponíveis no GBIF

O resultado de correspondência taxonômica para [Naso Lacepède, 1801](https://api.gbif.org/v1/species/match?name=Naso+Lacep%C3%A8de%2C+1801) foi exato, com a chave de gênero GBIF 2379541. Consulta de ocorrências, com paginação até o final:

- [offset 0, limite 300](https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&basisOfRecord=PRESERVED_SPECIMEN&mediaType=StillImage&limit=300&offset=0)
- [offset 300, limite 300](https://api.gbif.org/v1/occurrence/search?taxonKey=2379541&basisOfRecord=PRESERVED_SPECIMEN&mediaType=StillImage&limit=300&offset=300)

Foram recuperadas **346 ocorrências distintas** com pelo menos a categoria de mídia StillImage, não 346 fotografias de peixe. A consulta de gênero por chave é importante: uma busca textual pelo nome isolado retornou zero e não foi usada como ausência biológica.

### 2.1. Direitos do objeto de mídia

Encontramos **187 registros de mídia StillImage com licença individual marcada como permissiva** (165 CC BY 4.0, 22 CC0). São objetos e vínculos de mídia em ocorrências, não indivíduos independentes. A contagem inclui documentação, radiografias e imagens ainda não verificadas visualmente. Todos os **99 registros de mídia com menção expressa a vista lateral** no título ou descrição estavam fora do filtro: 74 USNM com condições de uso, 24 FMNH com CC BY-NC e um MCZ com CC BY-NC-SA. Portanto o número de fotografias laterais explicitamente descritas **e** permissivamente licenciadas nesse levantamento GBIF é zero, não uma conclusão de que nenhuma existe.

| Fonte publicadora | Ocorrências recuperadas antes do filtro | Mídias permissivas | Ocorrências com essas mídias | Resultado, sem inspeção dos pixels |
|---|---:|---:|---:|---|
| USNM (Smithsonian) | 130 | 13 CC0 | 12 | Todas identificadas como radiografias RAD; excluídas. Fotos laterais têm condições de uso. |
| NHMUK (Natural History Museum, Londres) | 107 | 125 BY | 107 | 115 páginas de registros de acesso, não imagens de peixe; 10 mídias possíveis em 10 ocorrências, com ambiguidades em alguns títulos. |
| SAIAB (South African Institute for Aquatic Biodiversity) | 34 | 35 BY | 34 | Metadados de voucher e foto/documentação; 32 ocorrências identificadas até espécie, duas apenas até gênero; confirmar mídia e direitos/atribuição. |
| ZMH | 17 | 0 | 0 | CC BY-SA, não elegível pelo critério definido. |
| AM (Australian Museum) | 16 | 0 | 0 | Licença individual ausente. |
| FMNH (Field Museum) | 15 | 0 | 0 | CC BY-NC. |
| MNHN (Paris) | 7 | 4 BY | 3 | Três vouchers; conteúdo/orientação desconhecidos; outras mídias NC-ND. |
| KU | 6 | 0 | 0 | Licença individual ausente. |
| NRM | 3 | 0 | 0 | Licença individual ausente. |
| MCZ | 2 | 0 | 0 | CC BY-NC-SA. |
| YPM (Yale Peabody Museum) | 2 | 2 CC0 | 2 | Duas fotos digitais identificadas como *N. lituratus*, com autoria explícita; orientação desconhecida. |
| BBM | 2 | 0 | 0 | Licença individual ausente. |
| CAS (California Academy of Sciences, incluindo SU) | 2 | 7 CC0 | 2 | Um voucher *N. lituratus* com cinco fotos, um voucher *N. caeruleacauda* com uma foto e uma radiografia; radiografia excluída. |
| QM | 1 | 0 | 0 | Licença individual ausente. |
| UCMP | 1 | 1 BY | 1 | Uma fotografia de exemplar identificada como *N. brevirostris*; verificar se de fato serve à anatomia externa e vista lateral. |
| SNSB-SPM | 1 | 0 | 0 | CC BY-SA. |
| **Total** | **346** | **187** | — | **Nenhuma mídia descrita explicitamente como lateral passou pelo filtro de licença.** |

Descontando apenas 115 registros de livros de acesso, 13 radiografias USNM e uma radiografia CAS, há um teto de **58 objetos de mídia** ligados a **52 ocorrências** nas seis fontes remanescentes. Não são 58 fotografias confirmadas: a modalidade, a qualidade, a atribuição, a duplicação, a identidade taxonômica e a unidade individual ainda exigem auditoria. Duas ocorrências SAIAB continuam no nível de gênero; a contagem máxima nominal de ocorrências com epíteto específico é 50. No NHMUK, um título usa *N. brevirostris?* e outro registra *Amphacanthus sp.* apesar do rótulo GBIF associado a *N. vlamingii*; manter em revisão, sem converter a normalização do GBIF em correção independente do exemplar. Há ainda sinônimos e entradas estranhas à classificação atual no conjunto bruto; não contá-los como espécies confirmadas.

O [conjunto SAIAB](https://api.gbif.org/v1/dataset/1aaec653-c71c-4695-9b6e-0e26214dd817), publicado pelo próprio instituto e identificado pelo [DOI 10.15468/pv7vds](https://doi.org/10.15468/pv7vds), declara CC BY 4.0, consistente com as licenças de cada mídia recuperada. A página independente de acesso à coleção não pôde ser confirmada (HTTP 403). Distribuição das 32 ocorrências específicas candidatas desta fonte: *brevirostris* (7), *hexacanthus* (6), *unicornis* (5), *lituratus* (3), *tuberosus* (2), *fageni* (2), e *annulatus, mcdadei, elegans, vlamingii, thynnoides, brachycentron, minor* (uma por espécie). Campos de descrição incluem referências a tubos, duplicatas e artefatos post mortem; não são garantia de corpo inteiro e nem de eventos independentes. Por exemplo, duas ocorrências *Naso* sp. não servem a um rótulo de espécie, mas eventualmente podem constituir referência de nível de gênero após revisão.

A [orientação de imagens do NMNH](https://naturalhistory.si.edu/research/vertebrate-zoology/fishes/collections-access/image-requests) delimita o uso de imagens encomendadas, reforçando que não se deve presumir liberdade comercial sobre todos os registros do museu. A fonte FDA abaixo é uma distribuição separada, com declaração de direitos em cada página. Uma declaração referente à cópia FDA não é uma autorização automática sobre outra cópia Smithsonian no GBIF.

## 3. Fonte adicional FDA — registros de referência e imagens individuais verificadas

A [consulta RSSL oficial](https://hfpappexternal.fda.gov/scripts/fdcc/?set=RSSL_seafood_barcode_data&type=basic&search=Naso&startrow=1&order=ASC&sort=) retornou **38 registros** (uma única página) relativos a **13 espécies**. A base é vinculada ao trabalho de [Bemis et al. (2023), DOI 10.1038/s41597-023-02306-9](https://doi.org/10.1038/s41597-023-02306-9): o projeto combina vouchers, cor de exemplares, dados de coleta e sequenciamento COI, com revisão de identificação taxonômica, fenotípica e genotípica. Seu acervo inclui coletas e mercados das Filipinas entre 2011 e 2019. Não é um conjunto pronto de fotos com rótulo de caráter nem uma validação de modelo de visão.

Conferimos as páginas detalhadas do RSSL e os correspondentes links de publicação FDA/Flickr. **32 registros apresentaram voucher USNM distinto, correspondência do rótulo e da identificação do exemplar na página de publicação, URL explícita de imagem e declaração de ausência de restrições autorais naquele objeto.** A formulação de direitos encontrada foi uma autorização de uso irrestrito, com crédito solicitado a Jeff Williams; atribuir sempre fotógrafo e colaboração BFAR-NFRDI/NMNH/FDA. A comprovação pertence a cada cópia FDA, não a uma licença inferida por categoria. Exemplo concreto: [publicação FDA de *N. tonganus*](https://www.flickr.com/photos/fdaphotos/53252005300) e [registo RSSL correspondente](https://hfpappexternal.fda.gov/scripts/fdcc/?set=RSSL_seafood_barcode_data&id=LUZ-201). Outro exemplo: [RSSL *N. hexacanthus*](https://hfpappexternal.fda.gov/scripts/fdcc/index.cfm?id=PI-0210&set=RSSL_seafood_barcode_data).

### 3.1. Contagem por espécie e nomenclatura aceita

Os nomes foram confrontados com a resposta de [WoRMS, gênero Naso, AphiaID 205230](https://www.marinespecies.org/rest/AphiaRecordsByName/Naso?like=false&marine_only=true), e com seus [descendentes](https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1). Todos os 13 nomes abaixo constavam como aceitos no momento da consulta; o identificador de referência é o AphiaID aceito, não o nome vulgar.

| Espécie aceita | AphiaID | RSSL total | Direitos individuais confirmados | Pendentes |
|---|---:|---:|---:|---:|
| *N. annulatus* | 219673 | 1 | 1 | 0 |
| *N. brachycentron* | 219664 | 1 | 1 | 0 |
| *N. brevirostris* | 219671 | 4 | 3 | 1 |
| *N. caeruleacauda* | 278003 | 1 | 1 | 0 |
| *N. hexacanthus* | 219667 | 5 | 4 | 1 |
| *N. lituratus* | 219665 | 4 | 4 | 0 |
| *N. lopezi* | 278006 | 3 | 2 | 1 |
| *N. minor* | 219674 | 3 | 3 | 0 |
| *N. reticulatus* | 278009 | 1 | 1 | 0 |
| *N. thynnoides* | 219670 | 3 | 3 | 0 |
| *N. tonganus* | 278010 | 2 | 2 | 0 |
| *N. unicornis* | 219668 | 6 | 4 | 2 |
| *N. vlamingii* | 219672 | 4 | 3 | 1 |
| **Total** | — | **38** | **32** | **6** |

Os seis casos não confirmados permanecem separados: quatro páginas de detalhe não forneceram os campos necessários na tentativa direta (duas *unicornis*, uma *lopezi*, uma *hexacanthus*); outras duas forneceram voucher, mas não link de foto/Flickr (*brevirostris* e *vlamingii*). O índice e a existência de uma sequência ou voucher não substituem a confirmação individual dos direitos. Esses casos não foram somados ao conjunto elegível. A falha de uma resposta do servidor não significa inexistência definitiva do recurso.

O manifesto privado da conferência contém uma linha estruturada por cada um dos 32 vouchers, com fonte, imagem, comprovação de direitos, nome aceito e AphiaID; não é necessário publicar seus IDs ou URLs de arquivo em massa. Não foram coletados pixels, medições, contagens de caracteres, datas ou localização de coleta, nem comprovado que cada voucher seja um indivíduo biologicamente independente. Os 32 registros pertencem à mesma colaboração/fotógrafo; nenhuma separação independente por fonte pode ser construída só com esse acervo. O mesmo exemplar informado por outra base será agrupado, não contado novamente.

### 3.2. Arquivo científico e licenças em distribuição alternativa

O próprio projeto publicou [Color field photographs of voucher specimens](https://smithsonian.figshare.com/articles/dataset/Color_field_photographs_of_voucher_specimens/23185373), DOI [10.25573/data.23185373](https://doi.org/10.25573/data.23185373). A página Figshare lista licença CC BY 4.0 e arquivo total de 64,5 GB; o [registro DataCite](https://api.datacite.org/dois/10.25573/data.23185373) corrobora licença, origem e autoria. Não se baixou o arquivo. A composição dos arquivos individuais por espécie não pôde ser enumerada pela API nesta investigação (HTTP 403), e não se presume que a coleção contenha exatamente os mesmos 38 objetos da consulta RSSL. Antes de usar imagens individuais dessa distribuição, conferir arquivo específico, correspondência do voucher e eventual ressalva de direitos de terceiros. Não fazer download em massa de 64,5 GB por esse motivo.

## 4. Outras fontes avaliadas, não incluídas nas contagens confirmadas

- **Ifremer/SEANOE:** [Pictures of the main marine species caught in Reunion Island, DOI 10.17882/86537](https://doi.org/10.17882/86537), [DataCite](https://api.datacite.org/dois/10.17882/86537) verifica licença CC BY 4.0 e informa origem de fotografias de amostragem em campo ou dissecações de laboratório. As páginas Commons localizadas de [*N. hexacanthus*](https://commons.wikimedia.org/wiki/File:Nason_(Naso_hexacanthus)_(Ifremer_00761-87347).jpg), [*N. elegans*](https://commons.wikimedia.org/wiki/File:Nason_(Naso_elegans)_(Ifremer_00761-87346)_(cropped).jpg) e [*N. tuberosus*](https://commons.wikimedia.org/wiki/File:Nason_(Naso_tuberosus)_(Ifremer_00761-87348).jpg) declaram CC BY 4.0 e apontam à fonte institucional. Não há identidade individual verificável ou evento confirmado nos metadados inspecionados; recorte e PNG sem fundo não seriam indivíduos adicionais. Podem ser referências para verificar em outra rodada, não somadas ao corpus.
- **FishPix:** [termos da instituição](https://fishpix.kahaku.go.jp/fishimage-e/) vedam uso comercial. Excluir da base reutilizável.
- **Academia Sinica/Taiwan:** [exemplo de espécime *N. lituratus*](https://brmas.openmuseum.tw/specimen_fish/ASIZP0059645) mostra radiografia sob CC BY-NC 3.0 Taiwan; [registro taxonômico](https://brmas.openmuseum.tw/taxon/381283-fish) também apresenta restrições NC. Não entra na base.
- **Fishes of Australia:** [*N. hexacanthus*](https://fishesofaustralia.net.au/home/species/2196) e outras páginas são úteis na conferência de caracteres, mas imagens dependem de licença e procedência específicas. A existência de uma foto de referência não prova que seja de exemplar controlado ou vouchered. Não somar nesse levantamento.
- Publicações com figuras laterais de exemplares, por exemplo [*N. vlamingii* de Iwate](https://www.museum.kagoshima-u.ac.jp/ichthy/INHFJ_2021_006_051.pdf) e [*N. tergus* e comparadores](https://lkcnhm.nus.edu.sg/wp-content/uploads/sites/11/app/uploads/2017/06/59rbz205-211.pdf), são fontes científicas a auditar; não se concede licença automática à figura, nem se reutiliza sem confirmação individual. Fotos aquarísticas amadoras, ainda que permissivas, não foram incluídas por falta de identidade individual/rótulo científico independente demonstrado.

## 5. Interpretação e próximos passos

**A conclusão é de pré-viabilidade para uma revisão anatômica cega, não viabilidade demonstrada para treinamento/benchmark de espécie.** No bloco documental mais bem verificado, há no máximo quatro objetos por espécie e todos foram produzidos na mesma colaboração; não há divisão independente por fotógrafo/fonte. Os candidatos museológicos restantes têm modal, qualidade, identificação original e independência pendentes e podem incluir espécimes preservados e artefatos. Nenhuma classe foi escolhida com base em desempenho.

Próximo passo controlado:

1. Congelar o inventário privado e protocolo de seleção/limites antes de observar resultados. Verificar unidade de cada voucher, origem da coleta/evento, rótulo, direitos/atribuição por cópia, possíveis duplicações entre fontes e grupos de campanha/autor. Nunca distribuir uma cópia com licença diferente por associação.
2. Inspecionar, sob as licenças já confirmadas, o conjunto FDA e outras fontes qualificadas. Registrar corpo inteiro, plano lateral, dano, oclusão, escala, região diagnóstica visível, estágio/sexo quando conhecidos e condição fresca/preservada/cativa. Não imputar ausências; desconhecido e região não observável são estados distintos.
3. Preparar o teste de visibilidade anatômica com anotadores cegos ao nome atribuído, localidade e fonte, com campos de observabilidade por caráter (e.g. dorso, nadadeiras anal e dorsal, caudal, placas pedunculares, perfil da cabeça). Usar referências científicas independentes e fazer dupla leitura; separar o diagnóstico de juvenis/adultos e não inferir sexo quando ausente.
4. Determinar se algum recorte pré-especificado contém suporte suficiente para treinamento, calibração e conjunto de teste retido de indivíduos e fontes independentes, incluindo congêneres desconhecidos. Comparar somente domínios compatíveis. Quando identificações puderem ser sustentadas apenas até gênero/família, sinalizar explicitamente a abstenção em espécie. Em eventual etapa de campo, testar peixe recortado versus cena integral e apenas fundo para excluir atalhos de identidade de contexto, fotógrafo e local.
5. A meta do usuário (mínimo 80% top-1 de espécie em teste independente, com suporte adequado, não acerto de gênero/top-k) continua um critério de sucesso futuro, **não** um resultado obtido. Se não houver dados suficientes, registrar o impedimento e não fabricar um treino ou uma estimativa.

## 6. Verificação independente e estado

Uma segunda verificação independente reproduziu a consulta GBIF (346 ocorrências, 99 menções laterais restritas, 187 registros de mídia individualmente licenciados como permissivos) e a consulta FDA (38 registros e contagens por espécie), verificou duas páginas FDA e conferiu a unicidade dos 32 vouchers e URLs da imagem no manifesto. Isso confirma a consistência documental da pré-viabilidade, não constitui revisão biológica independente dos pixels de cada exemplar. A revisão visual permanece pendente.

Nenhuma imagem/arquivo de pesos foi baixado, nenhum modelo treinado ou avaliado, nenhuma coleta foi artificialmente criada, não houve gasto, contato com a instituição, mudança de repositório ou publicação de mídias.

**Seguimento, 1/1/2027 UTC:** [aquisição e triagem real de quatro
fotografias de vouchers SAIAB](NASO_SAIAB_CONTROLLED_PREVIEWS_20270101.pt-BR.md),
direitos declarados por mídia e recuperação dos JPEGs no servidor
institucional. Duas passaram a triagem geométrica por dois leitores,
mas uma tem rótulo histórico em conflito com a taxonomia moderna;
nenhuma liberada para inferência, treino ou teste independente.

**Seguimento, 1/1/2027 UTC:** [vinculação de material-tipo no MNHN](NASO_MNHN_TYPE_LINKAGE_20270101.pt-BR.md)
verificou três fichas, mas somente dois grupos conservadores; nenhuma mídia recuperada.
