# Naso — pré-viabilidade documental de fotografias subaquáticas (etapa 2)

**Estado:** pré-triagem exclusiva de metadados, sem aquisição nem inspeção de pixels, sem conjunto de treino/teste definido e sem medição de desempenho. Gabriel aprovou o gênero *Naso* e duas etapas separadas: primeiro, fotografias laterais controladas de espécimes; depois, fotografias subaquáticas reais de peixes vivos. Este levantamento não muda a ordem das etapas, não fecha classes e não implica disponibilidade de imagens elegíveis para treinamento. Data da consulta: 30/12/2026 UTC (29/12 BRT).

## Taxonomia e fonte

O gênero *Naso* corresponde ao [WoRMS AphiaID 205230](https://www.marinespecies.org/aphia.php?p=taxdetails&id=205230) e ao [iNaturalist taxon ID 52453](https://www.inaturalist.org/taxa/52453-Naso). Na consulta [AphiaChildrenByAphiaID](https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1), 39 registros de nomes de espécie retornaram, dos quais 21 aceitos. O nome *Naso francolina* aparece como incerto no WoRMS, não como uma 22ª espécie aceita; sinônimos e grafias incorretas não são classes distintas. A lista aceita figura integralmente na tabela abaixo. A coincidência nominal entre plataformas não é comprovação da identificação de um indivíduo; congelar referências nomenclaturais antes da seleção final.

## Método: iNaturalist

Consulta [observações por gênero](https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=research&photo_license=cc-by%2Ccc0&captive=false&per_page=200&order_by=id&order=asc&page=1), com `page=1…10`. Campos: pesquisa (`quality_grade=research`), `captive=false`, filtro de licença de foto `cc-by,cc0`, ordem crescente por ID e 200 resultados por página. Primeira passagem obteve 1.814 observações (nove páginas de 200 e uma de 14), todas com nome/rank exato de espécie aceita; nenhuma identidade de observação repetida. Segunda passagem separada da mesma auditoria, 2026-12-30T00:12:13.344502Z–2026-12-30T00:13:14.245473Z, reproduziu 1.814 observações com o mesmo total informado em todas as páginas. Uma verificação adicional independente da página 10 confirmou o total 1.814, 14 observações e 19 fotos retornadas (18 BY, 1 CC0; sem aplicar o filtro estrito nessa verificação pontual). A paginação foi espaçada para reduzir carga no serviço. Não há garantia de estabilidade futura de uma API viva.

Para cada objeto de foto efetivamente retornado pelo endpoint, verificar código literal `cc-by` ou `cc0`, presença de ID e atribuição, e ausência de marcação `hidden`. Esses códigos são metadados, não verificação jurídica individual do texto da licença; antes de aquisição verificar a versão correta da licença, autoria e proveniência na página/arquivo original. Não se presumiu que a licença da observação se aplique às fotos ou que a resposta filtrada liste todas as fotos existentes na observação.

**Critério estrito adicional:** `community_taxon_id == taxon.id`, `num_identification_disagreements == 0`, identificador de observador e data de observação presentes. O nome e rank precisam corresponder a uma espécie WoRMS aceita. O resultado é uma concordância comunitária em metadados, não um diagnóstico de especialista, espécime-voucher verificado ou prova de que a foto mostra apenas o indivíduo indicado. Nenhuma identidade de observador, data individual ou coordenada é incluída neste relatório. Contagens de observadores e dias de observação são agregadas em memória.

- 1.814 observações passaram o filtro inicial; 1.800 passaram o estrito (14 excluídas).
- 2.513 IDs distintos de fotos somados por espécie na triagem inicial; 2.512 IDs distintos globalmente. Uma foto foi associada a observações sob nomes diferentes: *N. lituratus* e *N. unicornis*. Quarentena obrigatória das duas associações em toda aquisição futura; nunca resolver o rótulo por votação ou mover apenas uma associação a outro split. Collision identificada sem publicar ID bruto.
- 2.499 IDs de fotos estritas somados por espécie antes da quarentena (2.027 CC BY, 472 CC0). Como não foi verificado se as duas associações conflitantes passam o filtro estrito, não se reivindica 2.499 fotos elegíveis globais nem uma quantidade pós-quarentena.
- 315 observadores únicos e 1.117 agrupamentos observador–data globais na triagem inicial; os somatórios estritos por espécie são 663 observadores e 1.415 observador–dias, que não equivalem a grupos globais independentes. O mesmo observador pode aparecer em várias espécies.

## Tabela completa

As colunas BY e 0 são IDs distintos das fotos com o respectivo código de licença **dentro de cada espécie**, após filtro estrito e antes de quarentena. Eventos são pares observador–data, aproximação grosseira de evento fotográfico, e não indivíduos confirmados. Obs máximo e top 3 indicam número de observações estritas atribuídas ao maior contribuidor e à soma dos três maiores (sem nomes). As colunas Commons são outro conjunto de metadados, descrito a seguir, não adicionáveis ao iNaturalist.

| Espécie aceita | iNat obs inicial | iNat obs estrita | BY | CC0 | Eventos estritos | Observadores estritos | Obs maior | Obs top 3 | Commons entradas | Commons raster candidato | Commons artistas |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *N. annulatus* | 25 | 24 | 33 | 2 | 24 | 16 | 5 | 10 | 46 | 21 | 13 |
| *N. brachycentron* | 78 | 78 | 100 | 24 | 70 | 47 | 6 | 16 | 16 | 12 | 7 |
| *N. brevirostris* | 179 | 176 | 196 | 50 | 143 | 79 | 21 | 38 | 65 | 13 | 9 |
| *N. caeruleacauda* | 9 | 9 | 6 | 8 | 8 | 5 | 3 | 7 | 1 | 1 | 1 |
| *N. caesius* | 3 | 3 | 4 | 0 | 3 | 3 | 1 | 3 | 2 | 1 | 1 |
| *N. elegans* | 196 | 194 | 219 | 56 | 145 | 70 | 23 | 55 | 60 | 9 | 7 |
| *N. fageni* | 5 | 5 | 4 | 1 | 4 | 4 | 2 | 4 | 6 | 5 | 3 |
| *N. hexacanthus* | 62 | 62 | 71 | 20 | 49 | 19 | 22 | 37 | 22 | 9 | 9 |
| *N. lituratus* | 512 | 506 | 532 | 137 | 389 | 178 | 42 | 77 | 159 | 122 | 43 |
| *N. lopezi* | 6 | 6 | 7 | 2 | 6 | 3 | 4 | 6 | 4 | 1 | 1 |
| *N. maculatus* | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 429 | — | — |
| *N. mcdadei* | 3 | 3 | 2 | 1 | 3 | 3 | 1 | 3 | 429 | — | — |
| *N. minor* | 15 | 14 | 15 | 3 | 12 | 8 | 5 | 9 | 8 | 6 | 5 |
| *N. reticulatus* | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 429 | — | — |
| *N. tergus* | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0† | 0† | 0† |
| *N. thynnoides* | 5 | 5 | 2 | 3 | 4 | 4 | 2 | 4 | 4 | 0 | 0 |
| *N. tonganus* | 15 | 14 | 17 | 2 | 14 | 9 | 6 | 8 | 6 | 4 | 4 |
| *N. tuberosus* | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 6 | 5 |
| *N. unicolor* | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0† | 0† | 0† |
| *N. unicornis* | 528 | 528 | 636 | 116 | 411 | 157 | 115 | 160 | 105 | 44 | 21 |
| *N. vlamingii* | 173 | 173 | 183 | 47 | 130 | 58 | 29 | 57 | 143 | 102 | 34 |
| **Soma por espécie** | **1.814** | **1.800** | **2.027** | **472** | **1.415** | **663** | — | — | **658** | **356** | **163** |

† Nenhum membro direto retornado; não se comprovou existência da categoria ou ausência de material em outros pontos da plataforma. 429 = resposta HTTP Too Many Requests, sem repetição imediata; desconhecido, nunca zero. Somatórios por espécie não são conjuntos globais independentes.

## Método: Wikimedia Commons

Entre aproximadamente 00:10 e 00:12 UTC, consulta de arquivos por categoria direta para cada espécie aceita. Exemplo [Category:Naso elegans](https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=categorymembers&gcmtitle=Category:Naso%20elegans&gcmtype=file&gcmlimit=100&prop=imageinfo&iiprop=extmetadata%7Cmime&iiextmetadatafilter=LicenseShortName%7CLicense%7CUsageTerms%7CArtist%7CCredit%7CImageDescription%7CDateTimeOriginal%7CAttributionRequired). Usar `continue` e `gcmcontinue` quando fornecidos; *lituratus*, *unicornis* e *vlamingii* excederam 100 entradas. Não percorrer subcategorias nesta passagem.

18 consultas sem erro (incluindo duas sem resultados diretos); *maculatus*, *mcdadei* e *reticulatus* retornaram 429 e ficaram sem contagem. 658 entradas diretas somadas. Filtrar MIME raster (`image/jpeg`, `image/png`, `image/tiff`, `image/webp`), metadado literal `cc-by-1.0/2.0/2.5/3.0/4.0`, `cc0`, `cc-zero` ou `pd` e campo Artist presente. CC BY-SA, outras condições e licença ambígua ficaram fora do recorte atual. Artist normalizado por remoção de HTML, espaços e caixa serve apenas como aproximação de autoria; não equivale a pessoa física única, fotógrafo identificado ou fonte independente. A licença explícita no arquivo precisa de verificação antes da aquisição.

Resultado: 356 entradas candidatas por categoria, **353 IDs de página de arquivo únicos globalmente**, três IDs presentes em mais de uma categoria de espécie. Não havia ID comum entre *elegans* e *lituratus*; dois valores normalizados de Artist eram comuns, mas não identificam indivíduos nem eventos. Os arquivos podem incluir ilustrações, exemplares, aquários, fotografias de campo, cópias de iNaturalist/Flickr e outras mídias: raster não é sinônimo de fotografia. Portanto não somar as contagens do Commons às do iNaturalist, nem assumir domínio de imagem por categoria. Domínio e label são pendentes de revisão visual e de fonte.

## Indícios textuais e confusão geográfica

Em iNaturalist, expressões de mergulho/ambiente subaquático (e.g. underwater, scuba, snorkeling, diving, mergulho, buceo, plongée) no texto ou tags produziram apenas **171 observações estritas com pistas textuais e 198 IDs de foto somados por espécie**. Não são anotações visuais; a ausência de expressão não exclui uma imagem de mergulho, e sua presença não garante que cada foto seja subaquática. Exemplo: *N. elegans* teve somente 1 observação estrita com pista; *N. lituratus*, 46. A concentração também é forte: *hexacanthus* tem 22 observações com pista mas um único observador nessa subamostra; mesmo muitos dias de observação não estabelecem independência.

Em Commons, no título ou descrição, apenas quatro entradas candidatas exibiram pista subaquática (*brevirostris* 2, *elegans* 1, *vlamingii* 1); 21 exibiram pista de aquário (*brevirostris* 2, *lituratus* 3, *unicornis* 11, *vlamingii* 5). Os domínios permanecem desconhecidos sem revisão de pixels e contexto de fonte. As pistas de aquário NÃO demonstram fotografia lateral controlada de voucher; não são transferidas para etapa 1.

A revisão [Lim & Tan 2023, p. 1](https://lkcnhm.nus.edu.sg/wp-content/uploads/sites/10/2023/10/NIS-2023-0103.pdf#page=1) sinaliza confusão histórica *elegans–lituratus*, voucher de mercado anteriormente rotulado como *lituratus* e possível sobreposição em Bali. A usar como pista de auditoria, não como conjunto de treino ou prova de identificação silvestre. [iNat Place autocomplete Bali](https://api.inaturalist.org/v1/places/autocomplete?q=Bali&per_page=10) identificou a região administrativa Bali, ID 10782. Somente contagens regionais foram calculadas por pertencimento a `place_ids`, sem publicar coordenadas.

- Bali, *elegans*: 2 observações, 3 fotos, 1 observador, 1 observador–dia, ambas observações com consenso comunitário estrito.
- Bali, *lituratus*: 9 observações, 10 fotos, 6 observadores, 8 observador–dias, todas as observações com consenso comunitário estrito.
- 1 observador aparece nas duas espécies nessa região, nenhum par observador–dia comum; no conjunto mundial inicial, 15 observadores comuns, nenhum par observador–dia comum. Isso não comprova mesma estação, evento, indivíduo independente nem coocorrência.
  
Bali isolada não sustenta teste robusto do par; não escolher região por conveniência, nem utilizar distribuição como regra rígida de exclusão. Buscar outros estratos compartilhados quando houver suporte, sem vazar localização associada a registros sensíveis.

## Decisão e sequência proposta (provisória)

Uma porta de triagem exclusivamente documental (`>=100` fotos estritas e `>=40` observadores estritos, antes de revisão visual/quarentena) identifica seis candidatos para prosseguir na auditoria de disponibilidade da etapa 2: *brachycentron*, *brevirostris*, *elegans*, *lituratus*, *unicornis*, *vlamingii*. **Não é uma escolha final de classes.** Aplicar somente à interseção com as classes que efetivamente passarem a etapa 1 e à disponibilidade comprovada após verificação de domínio, proveniência, licença individual, rótulo e independência. Os cinco nomes com zero observações no iNat filtrado não são ausência na natureza. O teto de suporte é heterogêneo e muito inferior ao número de fotos em alguns casos; *unicornis* tem 115 de 528 observações concentradas em um único observador, *hexacanthus* 22 de 62. As espécies sub-representadas podem oferecer casos de congêneres desconhecidos, se os dados forem independentes e revisados, nunca rótulos artificiais.

Antes de adquirir imagens ou treinar na etapa 2, após a validação da etapa 1:

1. Congelar escopo e protocolo, sem ordenar classes por pontuação de modelo; realizar auditoria visual e de rótulo com fonte/documentação independente. Registrar visibilidade dos caracteres e distinguir “não observável” de “ausente”, adulto/juvenil e atributos incertos. Para o par *elegans–lituratus*, revisar caracteres diagnósticos em fonte primária independente e fazer anotação cega a espécie e local; não promover um contraste sem suporte.
2. Conferir direitos de cada foto e arquivo original, autoria, licença e seus termos. Verificar transferências iNaturalist↔Commons/Flickr como duplicatas possíveis e excluir inconsistências.
3. Criar grupos conectados por fotógrafo (inclusive em espécies distintas), observação/evento, mesma fonte/site quando suportado, duplicata exata e quase duplicata; preservar split de um grupo integralmente. Observador–dia não comprova indivíduo independente. Não usar nomes de fotógrafos, EXIF/geolocalização, etiquetas ou textos de origem como entrada de classificação. Preservar dados confidenciais fora dos artefatos públicos.
4. Pré-definir tarefas e conjunto de teste/calibração independentes, com desconhecidos/congêneres não treinados e fundo sem peixe. Comparar peixe recortado, quadro integral e somente fundo no mesmo agrupamento de teste; testar site/fotógrafo retidos, avaliar confusão sem recorrer a pistas de ambiente. Se suporte insuficiente, registrar inviabilidade em vez de produzir métrica enganosa.
5. Relatar top-1 de espécie, desempenho por classe, suporte de grupos, intervalos de incerteza, cobertura/abstenção e falsa aceitação de desconhecidos. O objetivo de 80% de espécie requer teste independente com suporte adequado; acerto de gênero/família ou precisão somente em aceitos não substitui top-1 de espécie. Nenhum resultado numérico de modelo está disponível neste levantamento.

**Conclusão:** material documental abundante para investigar um piloto restrito de etapa 2; evidência atual não demonstra elegibilidade real, separação por caracteres, nem alcance dos 80%. Etapa 1 controlada permanece primeiro. Nenhuma foto baixada, nenhum treino, nenhuma modificação de repositório e nenhum gasto nesta investigação.

