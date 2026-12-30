# Acanthurus — séries de campo do Caribe: Belize e Curaçao (30/12/2026)

**Decisão:** duas fontes científicas distintas de imagens de campo, sem acesso confirmado a originais com direitos individuais e vínculo à unidade amostral. Nenhuma admissão ao piloto brasileiro. Os resultados de abundância e parasitologia abaixo servem exclusivamente para avaliar a aquisição, não constituem caracteres diagnósticos universais, amostras de treino ou desempenho Finder.

## Belize: Bilodeau et al. (2022)

[Artigo PLOS ONE e0263377](https://doi.org/10.1371/journal.pone.0263377), CC BY, descreve o Lighthouse Reef Atoll (Belize), coletas 2018–2019, séries de câmeras autônomas com intervalo nominal de 15 minutos. A classificação de mais de 13 mil imagens para treinamento é presença/ausência de peixe; os 92,5% relatados são classificação binária, não identificação de espécie. A comparação humana abrange 54 fotografias (três instantes em 18 câmeras) e observações em 20 sítios, com identificação por consenso de mergulhadores quando possível e agrupamento por sítio para reduzir contagem repetida. Não é 54 exemplares únicos nem avaliação de desempenho por espécie.

No [CSV original dos autores](https://github.com/silmanmr/PONE-D-21-10609/blob/main/CamValObsSp.csv), 302 registros (89 câmera, 213 mergulho), 54 grupos câmera/sítio-tempo e 20 grupos de mergulho; SHA-256 `34413eff6c7482c630a7c472814cf140a12dc0625c8da68e2458eee105608943`. A tabela contém as categorias vernaculares Blue Tang (9 registros de câmera, 9 de mergulho) e Surgeonfish (1 câmera, 5 mergulho). Nenhum dos cinco nomes científicos/AphiaIDs fixados consta literalmente. As categorias não são equivalentes a identificação taxonômica validada; não converter Blue Tang automaticamente em *A. coeruleus* nem Surgeonfish em uma espécie do gênero.

O arquivo não contém identificador de fotografia, data individual de captura nem direitos por ativo; o [código original de composição comunitária](https://github.com/silmanmr/PONE-D-21-10609/blob/main/CommunityComposition.R) agrega ocorrência por sítio e método. O [DOI Harvard Dataverse publicado](https://doi.org/10.7910/DVN/5IOMOW) contém a letra O final, e a API oficial retornou HTTP 403; a licença do artigo não comprova a licença do acervo. A tentativa inicial com zero em vez de O não fundamenta qualquer conclusão. Nem lista de ativos nem originais verificados. Se houver futura liberação de originais, seria preciso ligar cada foto à identificação, direitos e evento; nenhuma imagem de Belize é teste brasileiro recente.

## Curaçao: de Wit & Johnson (2024)

[Marine Biology 171:110](https://doi.org/10.1007/s00227-024-04426-1), [PDF versão publicada depositado pela equipe na Universidade do Colorado](https://www.colorado.edu/lab/johnson-laboratory/sites/default/files/attached-files/s00227-024-04426-1.pdf), p.1 direitos exclusivos Springer. A licença aberta de uma versão preliminar ou das tabelas não reclassifica os direitos dessa versão/figuras.

Métodos pp.4–5 e resultados p.7: investigação de *A. tractus* (AphiaID fixado pelo Finder 301914) em 35 sítios de Curaçao, fevereiro de 2022 a janeiro de 2023, em duas profundidades. Foram registrados 5.968 peixes em 214 transectos; 845 não permitiram contagem confiável de lesões, 5.123 entraram na análise, 4.495 foram avaliados por dois revisores. A prevalência observada de lesões foi de aproximadamente 70%. Os vídeos de adultos selecionados por visibilidade foram revistos por timestamp e posição para quantificar lesões em um flanco. Embora o procedimento procure evitar repetir o peixe, não certifica identidades únicas entre transectos; revisores e frames do mesmo peixe não são indivíduos independentes.

As manchas relatadas são patológicas e variáveis, não uma marca específica obrigatória. Os exemplos da figura 1 têm créditos dos autores e incluem uma sobreposição de contagem; não há vínculo público com o vídeo original, licença individual ou voucher. O critério de qualidade para contar lesões não demonstra visibilidade de todos os caracteres diagnósticos de espécie. Para futura validação, a patologia é estrato de robustez e possível atalho visual do modelo, não motivo para inferir a espécie; ausência de manchas em um flanco não demonstra ausência no corpo.

### O que está efetivamente registrado como dado aberto

Os quatro DOI v1 citados no artigo foram confirmados pelo registro oficial DataCite:

| DOI Figshare | Título registrado | Tamanho registrado |
|---|---|---:|
| [10.6084/m9.figshare.25471969.v1](https://doi.org/10.6084/m9.figshare.25471969.v1) | fish.csv | 188.358 B |
| [10.6084/m9.figshare.25471975.v1](https://doi.org/10.6084/m9.figshare.25471975.v1) | metadata_fish.csv | 432 B |
| [10.6084/m9.figshare.25471978.v1](https://doi.org/10.6084/m9.figshare.25471978.v1) | metadata_transect.csv | 332 B |
| [10.6084/m9.figshare.25472086.v1](https://doi.org/10.6084/m9.figshare.25472086.v1) | transect.csv | 2.191 B |

Consulta `https://api.datacite.org/dois/<DOI>` em 30/12/2026, HTTP 200, CC BY 4.0 nos quatro registros. Os títulos e descrições correspondem a contagens de lesões e metadados tabulares, não a vídeos; a API Figshare direta retornou 403 nos quatro. Não obtivemos os CSV originais, não presumimos campos ou correspondências das suas linhas, nem alegamos ausência de vídeos privados arquivados. A existência dos arquivos audiovisuais na coleta é documentada, mas acesso público e direitos de utilização não foram estabelecidos. A série é um possível recurso complementar para o controle extrarregional *tractus* em etapa de campo, somente após autorização, verificação do original, reidentificação e agrupamento por evento/indivíduo. Não conta para teste brasileiro.

## Reconciliação das duas leituras

Segundo leitor independente leu os dois artigos originais, o arquivo CamValObsSp.csv, os metadados DataCite e tentou os repositórios originais. Confirmou contagens por tipo e categorias vernaculares em Belize, método binário, 54 fotos de comparação, DOI correto e erro de acesso. Confirmou em Curaçao os 35 sítios/214 transectos, totais de peixes e lesões, seleção de adultos, contagem de um flanco, avaliação repetida e ausência de liberação audiovisual nos quatro registros CSV. Ambos leram o PDF autoral publicado, não a legenda de uma figura como diagnóstico independente. Sem aquisição de pixels, sem transcrição de tabelas protegidas, sem fatos estruturados novos, sem treinamento; manter o [gate](ACANTHURUS_BR_INTAKE_GATE.pt-BR.md) e os pisos prospectivos. Não iniciar contato externo sem autorização específica.
