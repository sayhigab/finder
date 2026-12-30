# Reef Life Survey: galeria costeira e recorte real dos dados abertos

**30/12/2026 UTC, duas leituras independentes.** O [programa Reef Life Survey](https://reeflife.org/) mantém recursos de biodiversidade marinha e galerias de espécies. Consulta ao conteúdo textual indexado das páginas públicas (sem acessar arquivos de imagem). Em ambas as leituras, solicitações diretas ao HTML das cinco páginas retornaram HTTP 403; não contornar. As contagens abaixo descrevem somente o conteúdo textual que a busca pública apresentou, não inventário confirmado por acesso direto ou download de mídia.

| Táxon | Página RLS | Itens com legenda da galeria | Itens atribuídos ao Brasil |
|---|---|---:|---:|
| *A. bahianus* | [espécie](https://reeflife.org/species/acanthurus-bahianus/) | 1 | 1 |
| *A. chirurgus* | [espécie](https://reeflife.org/species/acanthurus-chirurgus/) | 5 | 1 |
| *A. coeruleus* | [espécie](https://reeflife.org/species/acanthurus-coeruleus/) | 7 | 1 |
| *A. tractus* | [espécie](https://reeflife.org/species/acanthurus-tractus/) | 4 | 0 |
| *A. monroviae* | não resolvida | desconhecido | desconhecido |

Não somar as miniaturas repetidas às legendas; não contar thumbnails de espécie similar como imagem do alvo. Há 17 itens textuais, dos quais os três brasileiros são de Abrolhos, Bahia, com o mesmo crédito fotográfico. Não há data de captura, voucher, identificador de indivíduo ou ligação ao evento de censo na legenda. Isso indica acervo potencial de interesse, mas não comprova três campanhas, independência da Rede Abrolhos, qualidade visual, identificação dupla ou foto de 2024+. Entre os demais registros, *chirurgus* nos EUA/Panamá/Bonaire; *coeruleus* em Belize/Bonaire/EUA; *tractus* em Bonaire/Belize/Colômbia. O nome e distribuição de páginas informativas não substituem a nomenclatura fixada e a revisão original; manter os dois controles separados.

## Direito de mídia versus dados de censo

O [rodapé da página bahianus](https://reeflife.org/species/acanthurus-bahianus/) atribui copyright fotográfico aos fotógrafos e direciona solicitações de uso a eles. O [registro institucional da Universidade da Tasmânia](https://researchdata.edu.au/reef-life-survey-conservation-website/1730400) também exige permissão antes de usar fotografias, apesar de classificar o acesso ao recurso como aberto. A licença de um conjunto de dados de censos não se transfere automaticamente às fotos. Nenhuma licença permissiva individual confirmada, nenhuma autorização solicitada.

A [publicação Global reef fish dataset no GBIF](https://doi.org/10.15468/qjgwba), UUID `38f06820-08c5-42b2-94f6-47cc3e83a54a`, declara CC BY 4.0 e data de publicação de 30/10/2026. API oficial (duas consultas independentes, 30/12/2026): [faceta de país](https://api.gbif.org/v1/occurrence/search?datasetKey=38f06820-08c5-42b2-94f6-47cc3e83a54a&limit=0&facet=country), 329.775 ocorrências indexadas; 326.976 Austrália (AU), 1.609 Ilha Christmas (CX), 1.190 Ilha Norfolk (NF), soma igual ao total. Nenhum registro Brasil na publicação indexada. As chaves GBIF 5209181/5209174/5209188 correspondem exatamente aos três nomes, conferidas no endpoint species/match. As três consultas separadas com `country=BR&taxonKey=<chave>&limit=0`, depois `mediaType=StillImage` e `year=2024,2026`, retornam zero, assim como consultas globais dos três táxons nesse dataset. Isso não invalida as fotos brasileiras referidas no portal RLS nem prova ausência dos peixes no Brasil; o título global não garante abrangência da publicação indexada. Censos visuais e fotoquadrats de substrato não são bancos de imagens individuais de peixes.

## Consequência

A origem RLS é relevante para uma futura revisão por especialistas e eventual confirmação de acervo. O fato de a legenda brasileira usar o mesmo local e crédito para os três táxons recomenda uma ligação conservadora de fonte/coorte até comprovar datas e eventos diferentes, sem afirmar que foram a mesma viagem. Não usar contagens ou abundância ecológica como suporte de imagens. **Zero novos ativos elegíveis e zero capturas independentes demonstradas; nenhum pixel aberto.** Não contatar a instituição ou os fotógrafos sem autorização.
