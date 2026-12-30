# Acanthurus brasileiro — metadados de coleções com material preservado

30/12/2026 UTC. Auditoria de disponibilidade para a etapa controlada. Duas consultas independentes, por dois leitores, à API e às páginas institucionais, reconciliadas antes da publicação. Busca apenas de metadados públicos; não identifica indivíduos a partir das fotos, não substitui pesquisa sobre exemplares frescos nem confirma direitos de fotografia. Não copiar registros, imagens individuais, coordenadas ou dados de coletores.

## Filtro e resultados

[API GBIF species/match](https://api.gbif.org/v1/species/match) com `rank=SPECIES`, `kingdom=Animalia` e cada nome científico retornou correspondência exata aceita, uso 5209181 (*A. bahianus*), 5209174 (*A. chirurgus*) e 5209188 (*A. coeruleus*), confiança 100 no filtro com reino; segunda leitura sem o filtro de reino retornou os mesmos três IDs, correspondência EXACT e confiança 99. Esses scores são da correspondência nominal, não confiança de identificação de espécimes. Esses IDs GBIF não substituem os AphiaIDs do plano. A [API de ocorrências](https://api.gbif.org/v1/occurrence/search) foi consultada com `taxonKey=<ID>&country=BR&basisOfRecord=PRESERVED_SPECIMEN&limit=300&offset=0`. Os três resultados terminaram na primeira página e o número de chaves de ocorrências distintas coincidiu com a contagem. Consulta separada acrescentou `mediaType=StillImage&limit=0`. O país refere-se à ocorrência e não à sede da coleção; não é filtro de endemismo.

| Táxon | Registros preservados | Registros com StillImage | Registros sem individualCount |
|---|---:|---:|---:|
| *bahianus* | 181 | 2 | 68 |
| *chirurgus* | 156 | 4 | 70 |
| *coeruleus* | 80 | 1 | 46 |
| Total | 417 | 7 | 184 |

O acervo NHMUK responde por todos os sete registros com imagem; cada um tem um JPEG com título indicativo de página de registro, e direito da própria mídia registrado CC BY4.0, não uma foto de corpo de peixe confirmada. Não baixar imagem nem contar essas páginas como observação visual. Quatro registros de *bahianus* publicados como *Teuthis bahianus* têm status GBIF SYNONYM, ainda associados ao nome aceito; não presumir revisão taxonômica individual. As duas leituras concordaram em 417 registros provenientes de 27 datasets. Os números são registros de catálogo, não total de peixes ou capturas independentes. Não havia repetição exata de occurrenceID não vazio dentro de cada consulta; isso não elimina duplicata de catálogo, publicação replicada, mesma campanha ou sinonímia histórica. Os 184 campos ausentes não são zero indivíduos.

## Principais coleções brasileiras que aparecem no filtro

| Dataset GBIF / instituição | *bahianus* | *chirurgus* | *coeruleus* | Total registros |
|---|---:|---:|---:|---:|
| [MZUSP](https://www.gbif.org/dataset/fef834cd-98f0-4095-af8a-a8c66c1eff24) | 51 | 47 | 30 | 128 |
| [UFES / CIUFES](https://www.gbif.org/dataset/bba95e72-e2df-420e-8de3-b7ca814037ae) | 25 | 23 | 4 | 52 |
| [UNICAMP / ZUEC-PIS](https://www.gbif.org/dataset/c0e8647d-dd4b-4300-8ad1-8c362fb21d75) | 37 | 11 | 4 | 52 |
| [Museu Nacional / UFRJ](https://www.gbif.org/dataset/cb692845-d58d-4171-a544-bfbf6d93f1da) | 18 | 13 | 6 | 37 |

MZUSP é identificada pelo dataset, pois `institutionCode` e `collectionCode` vieram vazios, embora todos os 128 registros tenham catalogNumber não vazio e distinto dentro de cada táxon. Assim, o resultado negativo da consulta mais estreita por `institutionCode` no relatório SC não implica ausência; esta consulta por táxon e dataset recupera correspondências numéricas aos vouchers já citados na literatura de Anderson 2015 (55397 e 55341) e Pereira 2021 (65263). Em ZUEC-PIS, as correspondências numéricas dos dois vouchers de Pinheiro 2015 (2826, 2823) aparecem no táxon esperado. São pistas de correspondência documental, não fotos nem prova de identidade atual; os vínculos requerem conferência com o acervo. Não exportar esses registros, e não somar novamente o voucher citado em artigo a seu registro catalogado. Nenhum dos 128/52/52/37 registros MZUSP/CIUFES/ZUEC/MNRJ traz mídia na API consultada. CIUFES e ZUEC têm catalogNumber não vazio e sem repetições exatas entre os registros dentro de cada alvo, mas número de tombo e individualCount não indicam independência de fotografia ou uma imagem para cada indivíduo do lote.

Licenças de datasets confirmadas pela [API GBIF dataset](https://api.gbif.org/v1/dataset): MZUSP CC BY4.0; CIUFES CC0; ZUEC-PIS e Museu Nacional CC BY-NC4.0. Os 52 registros de ZUEC-PIS indicavam CC BY4.0 no campo license, em conflito com a licença NC publicada do dataset. Não resolver automaticamente a favor da mais permissiva; usar aqui apenas estatística agregada para planejar aquisição, não copiar compilações. Em todos os casos a licença do registro não autoriza fotografias originais de terceiros.

## Disponibilidade institucional da fotografia

[MZUSP laboratório de ictiologia](https://mz.usp.br/pt/laboratorios/ictiologia/) descreve acervo científico de peixes; o [formulário de consulta às coleções](https://mz.usp.br/pt/pesquisa/colecoes-cientificas-orientacoes-e-procedimentos/formulario-para-visita-as-colecoes/) prevê solicitação à equipe. Não prova fotos dos 128 registros, autorização de uso ou disponibilidade para retirada. [ZUEC-PIS](https://www.ib.unicamp.br/museu_zoologia/colecoes_curadores) tem curadoria institucional e [página de tipos](https://www.ib.unicamp.br/museu_zoologia/colecaotipos) com termos de imagem; a [página do acervo no speciesLink](https://specieslink.net/col/ZUEC-PIS/) indica consulta sob autorização, condições de uso/redistribuição e zero registros com imagens naquele snapshot (05/11/2024). Nenhuma prova de vínculo fotográfico para os 52 registros desta consulta.

A página [CIUFES da UFES](https://oceanografia.ufes.br/pt-br/colecao-ictiologica-da-ufes) direciona ao speciesLink e ao [site da própria coleção](https://ictiolab.wordpress.com/ciufes/). A [galeria selecionada](https://ictiolab.wordpress.com/ciufes/pictures-and-copyrights/) explica que muitos animais do acervo foram fotografados logo após a captura, e outros em campo, em aquário ou após preservação. O título documental identifica o lote, espécie, captura e fotógrafo; direitos permanecem com os fotógrafos. Consulta direta ao HTML HTTP200, sem abrir arquivos de imagem: 137 atributos alt de imagem incluem CIUFES, nenhuma ocorrência de Acanthurus no HTML recuperado. É amostra da galeria, não inventário completo de originais, não prova ausência. O banco constitui uma pista particularmente útil para fotos frescas e vinculação a voucher, mas **zero fotografias de Acanthurus e direitos de reutilização confirmados**. Seria necessário verificar a existência de originais dos três alvos, modalidade, ligação ao indivíduo dentro do lote, qualidade e licença individual (atribuída pelo titular). Não presumir que todos os 52 registros foram fotografados.

**Resultado de aquisição:** nenhuma imagem elegível; nenhuma classificação, rótulo de treino ou perfil diagnóstico novo. A CIUFES é uma pista complementar para possível material fresco; MZUSP concentra mais registros de material preservado. O protocolo exige separar estado de preservação, coorte e captura. Nenhuma instituição foi contatada.
