# Naso — busca auxiliar de possível fotografia controlada no iNaturalist

**30/12/2026 UTC.** Esta é uma triagem exclusivamente por metadados para verificar se o iNaturalist poderia complementar material de coleção/voucher da etapa 1. Não muda o escopo: primeiro imagens laterais controladas de espécimes, depois fotografias subaquáticas de peixes vivos em avaliação separada. Não houve acesso/download de pixels, inspeção visual, identificação individual independente, contato, treino, alteração de repositório ou gasto.

## Fontes e consultas

Mesma taxonomia do [WoRMS gênero Naso, AphiaID 205230](https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1), 21 nomes aceitos, e [iNat gênero 52453](https://www.inaturalist.org/taxa/52453-Naso). Foram recuperadas todas as páginas de duas consultas públicas com **todas as três categorias de qualidade**, em vez de restringir previamente a pesquisa (material cativo geralmente recebe qualidade casual).

- [Organismo marcado não cativo](https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=casual%2Cneeds_id%2Cresearch&photo_license=cc-by%2Ccc0&captive=false&per_page=200&order_by=id&order=asc&page=1): 30/12/2026 00:17:15.400890–00:18:24.086520 UTC. Dez páginas: 9 × 200 + 142; total constante de 1.942 observações, nenhum ID de observação repetido. 1.814 research, 127 needs ID, 1 casual. 1.889 observações com rank exato e nome de espécie aceita no WoRMS.
- [Organismo marcado cativo](https://api.inaturalist.org/v1/observations?taxon_id=52453&quality_grade=casual%2Cneeds_id%2Cresearch&photo_license=cc-by%2Ccc0&captive=true&per_page=200&order_by=id&order=asc&page=1): 00:18:26.106373–00:18:29.630206 UTC. Uma página de 74 observações, sem IDs repetidos. Todas casual, 65 com rank/nome de espécie aceita no WoRMS.

Uma consulta independente de totais reproduziu 1.942 não cativas e 74 cativas. O [guia oficial iNaturalist de Data Quality Assessment](https://help.inaturalist.org/en/support/solutions/articles/151000169936-what-is-the-data-quality-assessment-and-how-do-observations-qualify-to-become-research-grade-) distingue observações verificáveis (incluindo ocorrência não cativa) de casual. O [guia captive/cultivated](https://help.inaturalist.org/en/support/solutions/articles/151000169932-what-does-captive-cultivated-mean-) esclarece que a marcação envolve organismo presente naquele lugar e momento por intenção humana. “Casual” não demonstra rótulo errado, mas não satisfaz Research Grade. A marcação captive, por si, não certifica aquário, sequer peixe vivo; pode incluir espécimes de gaveta ou outros contextos. Não reinterpretar a marcação individual sem evidência.

### Critérios de triagem e denominações

- Por observação: nome exato de uma espécie aceita, rank species, flag captive correspondente à consulta.
- Por foto **retornada**: código literal cc-by ou cc0, presença de ID e atribuição e ausência de hidden. Código de licença da API não comprova versão/licença/autoria no arquivo original; antes de qualquer aquisição verificar cada fotografia. Não assumir que licença da observação vale para fotos.
- Consenso adicional: community_taxon_id exatamente taxon.id, num_identification_disagreements == 0, observador e data presentes. Estrito pesquisa = consenso adicional **e** quality_grade=research. A concordância comunitária é apenas metadado, não confirmação científica independente.
- Os agrupamentos por observador e observador–dia são aproximações, não indivíduos ou eventos físicos demonstrados. Somar por espécie pode duplicar pessoas que observaram espécies diferentes. Nenhum identificador de observador, data individual, coordenada, texto privado ou ID de foto é publicado.

## Não cativos: somente pistas textuais de captura/espécime

Busca de palavras em description e tags, concatenadas e analisadas sem diferenciar maiúsculas e minúsculas. O filtro inclui termos ambíguos (fishing, specimen), para maximizar pistas úteis; não supõe rótulo de modalidade. A seguir, expressões efetivamente usadas, com sintaxe Python re.I e fronteira de palavra:

```text
capture: \b(caught|catch(?:es)?|captur(?:ed|a[do]s?|ar)|pescad[oa]s?|pêché(?:e?s?)?|landed|landings?|fish\s+market|seafood\s+market|mercad[oa]\s+(?:de\s+)?(?:peixe|pescado)s?|marché\s+(?:aux?|de)\s+poissons?|fishmonger|peixaria)\b
specimen: \b(specimen(?:s)?|exemplar(?:es)?|espécime(?:s)?|spécimen(?:s)?)\b
fishing: \b(fishing|pesca(?:ria)?|pêche|angler|angling|spearfish(?:ing)?|harpoon|arpão|harpon)\b
explicit_capture_context: \b(fish\s+market|seafood\s+market|caught\s+(?:by|on|with|in|at|from|off)|landed\s+(?:at|in|from)|captured\s+(?:by|with|in|at|from)|market\s+specimen|dead\s+specimen|preserved\s+specimen|freshly\s+caught|fresh\s+specimen|fillet(?:ed)?|fishmonger|peixaria|mercado\s+(?:de\s+)?peixe)\b
not_live: \b(dead|deceased|preserved|frozen|dried|fish market|seafood market|morto|morta|congelad[oa]|conservad[oa]|fixad[oa]|formalina|formalin|ethanol)\b
aquarium: \b(aquari\w*|aquário\w*|oceanarium|sea life|fish tank|tank raised|tank bred|captive|captivity|cativeiro)\b
underwater: \b(underwater|under.?water|scuba|snorkel\w*|free.?div\w*|diving|dive\b|mergulh\w*|subaqu\w*|buce\w*|plong\w*|sous.marin\w*|tauchen|tauchgang)\b
```

A união capture/specimen/fishing/explicit_capture_context/not_live retornou **somente 2 observações candidatas** das 1.942 consultadas:

| Espécie | Obs candidatas | Obs consenso/estrito pesquisa | BY | CC0 | Observadores | Observador–dias | Contexto textual explícito |
|---|---:|---:|---:|---:|---:|---:|---:|
| *N. brachycentron* | 1 | 1 | 5 | 0 | 1 | 1 | 1 |
| *N. lituratus* | 1 | 1 | 2 | 0 | 1 | 1 | 0 |
| **Global** | **2** | **2** | **7** | **0** | **2** | **2** | **1** |

As duas observações ativaram capture; nenhuma ativou palavra-chave underwater ou not_live. Nenhuma foto candidata apareceu em dois labels diferentes nesta subamostra; não implica que não haja cópia/duplicata perceptual. Um contexto lexical explícito ainda pode se referir a narrativa, atividade de pesca ou captura e não ao domínio da fotografia. Esta triagem não mede sensibilidade da busca (vocabulário parcial e descrições muitas vezes ausentes). Nenhuma pista permite afirmar pose lateral, ausência de distorção, escala, acesso de ambas as nadadeiras, condição fresca ou preservada, espécime individual identificado, qualidade ou fonte de voucher. **Zero espécimes laterais controlados certificados.**

## Cativos: inventário auxiliar separado, sem conversão para etapa 1

Do total de 74 observações com captive=true, 65 preservaram nome/rank exato de espécie aceita e ao menos uma foto com metadado BY/CC0 e atribuição. 93 IDs de foto únicos no conjunto global (80 BY, 13 CC0), 29 observadores e 45 observador–dias. Destas, apenas 28 observações com consenso adicional (27 fotos BY, 9 CC0; 14 observadores, 22 observador–dias globais). **Nenhuma tem qualidade Research Grade**, inclusive as de consenso adicional.

| Espécie | Obs cativas | BY | CC0 | Observadores | Observador–dias | Obs consenso | BY consenso | CC0 consenso | Observadores consenso | Observador–dias consenso |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| *N. annulatus* | 6 | 5 | 1 | 3 | 6 | 3 | 3 | 0 | 1 | 3 |
| *N. brevirostris* | 17 | 20 | 2 | 12 | 17 | 2 | 1 | 1 | 2 | 2 |
| *N. elegans* | 7 | 15 | 0 | 5 | 5 | 2 | 3 | 0 | 2 | 2 |
| *N. lituratus* | 11 | 11 | 7 | 9 | 11 | 7 | 6 | 5 | 5 | 7 |
| *N. maculatus* | 1 | 1 | 0 | 1 | 1 | 1 | 1 | 0 | 1 | 1 |
| *N. tonganus* | 2 | 2 | 0 | 2 | 2 | 1 | 1 | 0 | 1 | 1 |
| *N. unicornis* | 5 | 9 | 0 | 5 | 5 | 2 | 3 | 0 | 2 | 2 |
| *N. vlamingii* | 16 | 17 | 3 | 9 | 15 | 10 | 9 | 3 | 6 | 9 |
| **Global, deduplicado** | **65** | **80** | **13** | **29** | **45** | **28** | **27** | **9** | **14** | **22** |

Os 13 outros nomes aceitos não tiveram candidato nesta consulta. A busca textual aquarium retornou 9 observações (10 fotos: 9 BY e 1 CC0; 3 observadores / 4 observador–dias globais). O subconjunto com consenso adicional tem 6 observações e 7 fotos BY, mas **todas essas observações vêm de um único observador e apenas dois observador–dias**. Por espécie, pistas aquarium: *annulatus* 1 (0 consenso); *brevirostris* 2 (1); *elegans* 1 (1); *lituratus* 2 (2); *tonganus* 1 (1); *vlamingii* 2 (1). Nenhuma pista garante domínio aquário em cada foto ou sujeito independente. Ausência de collision de ID entre espécies nesta triagem não exclui duplicatas perceptuais, fotos de terceiros ou rotulagem errônea.

## Decisão de viabilidade

A revisão visual futura de **7 fotos em 2 observações não cativas** com pistas de captura é pequena o suficiente para auditoria manual, desde que sejam verificadas licença/proveniência e modalidade no momento autorizado. Porém o teto de independência é um observador–dia por espécie e não há nenhum voucher ou controle de pose certificado. O lote cativo (93 fotos) também permitiria auditoria manual, mas não sustenta a etapa 1 controlada tal como definida; se alguma foto for adequada, precisaria ser confirmada por protocolo de domínio, fonte e label independente, não por flag captive ou consenso sozinho. Nem 65 observações nem 93 fotos significam 65/93 espécimes únicos.

Manter cativos como **domínio auxiliar separado**, não contam para etapa 1 nem etapa 2 selvagem antes de triagem. Não é necessário reclassificar observações selvagens, criar labels artificiais ou baixar material agora. Fontes de coleções/vouchers permanecem prioritárias. Não alterar o protocolo para encaixar pequena amostra. O objetivo de >=80% top-1 em teste independente não pode ser validado por dados tão concentrados, e nenhuma métrica foi medida.

**Resultado:** fonte insuficiente para expandir material de etapa 1 em escala; possibilidade de auditoria pontual futura de duas observações com pista textual de captura, sem afirmar elegibilidade de uma única foto.
