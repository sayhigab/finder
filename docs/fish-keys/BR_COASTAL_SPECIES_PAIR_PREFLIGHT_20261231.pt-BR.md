# Alternativa de teste por espécies costeiras brasileiras — três pares comparados

31/12/2026, 22h32 UTC. A [triagem de gêneros no Brasil](BR_COASTAL_GENUS_FEASIBILITY_20261231.pt-BR.md) e o [teste de gêneros em regiões mistas](ACANTHURUS_GENUS_QUALITY_EXPOSURE_20261231.pt-BR.md) não resolveram a disponibilidade de material qualificado para Acanthurus. A investigação abaixo não troca essa prioridade: testa se espécies brasileiras que também ocorrem em outras localidades podem ter suporte para uma segunda linha de desenvolvimento. Não se limita a chave por região, não se usa localidade como diagnóstico do peixe, e um resultado global não representa o Brasil.

## Seleção fixada antes de acessar imagens

- **Diodon:** holocanthus e hystrix na lista de [Costa dos Corais, Pereira et al. 2021](https://doi.org/10.1590/1982-0224-2021-0071). AphiaIDs 127402 e 127403, IDs iNaturalist 49269 e 52313. Não inclui todos os congêneres; o ICMBio também lista *D. eydouxii*.
- **Gymnothorax:** funebris e moringa no [inventário demersal RJ–SC](https://www.scielo.br/j/bn/a/DSVpmWSMyV97mqxhmG3pdvn/?ilang=en&lang=en), vouchers AZUSC2108 e AZUSC2710. AphiaIDs 158583 e 158584; iNat 120125 e 128105.
- **Sphoeroides:** greeleyi e testudineus no [inventário de Ilha de Santa Catarina](https://doi.org/10.1590/1676-0611-BN-2018-0684), vouchers TETRA 2011.032.1251 e 1998.024.1243. AphiaIDs 275276 e 158936; iNat 57377 e 317382.

Os seis nomes foram verificados como espécies marinhas aceitas no [WoRMS](https://www.marinespecies.org/rest/) e exatas/ativas no iNaturalist (consulta nominal anterior ao preflight). São pares comparáveis de espécies documentadas no litoral brasileiro, não inventários completos nem classes já resolvidas.

## Mesmo filtro para os três candidatos

[API iNaturalist](https://api.inaturalist.org/v1/docs/) de 2024-01-01 até 2026-12-31, grau research, não cativo, licença de foto declarada CC BY/CC0. As contagens nominais foram verificadas em duas ordens, global e Brasil. Nas consultas globais completas, 100 por página crescente e 50 decrescente, verificamos novamente identidade exata do táxon ativo, comunidade concordante sem desacordo declarado, observador e data, ao menos um identificador atual distinto do observador concordante, direitos declarados da mídia individual, atribuição, dimensão original menor ≥800 px, flags e ações moderadoras. A correspondência nos dois sentidos foi exata; nenhuma colisão de ID de observação ou de mídia compartilhada. As contagens brasileiras pelo ID de lugar dos registros globais coincidiram com as consultas brasileiras separadas. Não abrimos pixels nem usamos saídas de modelo.

| Espécie | Nominais globais | Estritas globais (fotos) | Observadores globais | Nominais Brasil | Observadores Brasil |
|---|---:|---:|---:|---:|---:|
| *D. holocanthus* | 315 | 294 (482) | 124 | 2 | 1 |
| *D. hystrix* | 411 | 383 (679) | 156 | 2 | 2 |
| *G. funebris* | 90 | 80 (154) | 37 | 7 | 6 |
| *G. moringa* | 130 | 108 (172) | 36 | 3 | 2 |
| *S. greeleyi* | 30 | 27 (54) | 15 | 25 | 13 |
| *S. testudineus* | 95 | 93 (213) | 52 | 18 | 9 |

O limite usa 10 vagas de calibração + 20 de teste por espécie, 60 por par, um observador no máximo por vaga, inclusive entre espécies. Não cria partição nem contabiliza desenvolvimento/treino. A folga de Hall expressa apenas a robustez matemática a perdas arbitrárias de proxies, não grupos de captura confirmados.

| Par | Máximo global /60 | Folga global | Máximo só Brasil /60 |
|---|---:|---:|---:|
| Diodon | 60 | +94 | 3 |
| Gymnothorax | 52 | −8 | 7 |
| Sphoeroides | 45 | −15 | 18 |

## Decisão e cautelas

Diodon é a melhor alternativa **para investigar um teste parcial, não para declarar acurácia**: reúne margem global ampla usando o mesmo filtro, ao contrário das outras duas opções. Não demonstrou suporte brasileiro por si só. Antes de qualquer avaliação, excluir observadores/fotos previamente expostos, controlar geografia para evitar confundir espécie com região, revisar taxonomia histórica (*D. holocanthus* / *D. bocagei*), obter referências de desenvolvimento separadas e confirmar direitos individualmente, peixe em foto, modalidade de campo, visibilidade dos caracteres, eventos/sítios e identificação. Um desconhecido congênere (inclusive *D. eydouxii*) não deve ser forçado a uma dessas duas classes. Sem controles e congelamento prospectivo, nenhum modelo treinado ou validado.

As [chaves auditadas KEY-1110](reports/KEY-1110.pt-BR.md) e [KEY-415](reports/KEY-415.pt-BR.md) já cobrem os dois nomes. O estudo primário [Leis 1978](https://spo.nmfs.noaa.gov/sites/default/files/pdf-content/fish-bull/leis.pdf) separa variação atlântica/indo-pacífica e alerta para alterações de manchas e ontogenia. A presença de espinhos no pedúnculo caudal é hipótese observável quando visível, mas não se afirma ausência quando o pedúnculo está ocluído. Manchas da nadadeira não são universais em juvenis. Espécimes inflados não conservam proporções comparáveis. Não misturar conceitos antigos com o reconhecimento posterior de bocagei; não reproduzir as chaves.

Fonte de espécimes alternativa: a lista pública [FDA RSSL](https://hfpappexternal.fda.gov/scripts/fdcc/index.cfm?set=RSSL_seafood_barcode_data&showAll=true&type=basic), HTTP 200, contém 9 linhas Diodon: 6 holocanthus, 3 liturosus, nenhuma hystrix; nove vínculos nominais a vouchers e indicação de imagem, sem verificação do arquivo individual nesta consulta. Todos os seis holocanthus pertencem ao recorte de prospecção do acervo FDA; não equivalem a fotos brasileiras, peixe vivo ou coortes independentes. Não basta para um par de espécies controladas.

Reprodução: `PYTHONPATH=src:. python -m experiments.coastal_species_pair_preflight`. [Resultado agregado](BR_COASTAL_SPECIES_PAIR_PREFLIGHT_AGGREGATE.json).

### BOLD/GBIF: outra fonte de referência de espécimes

[API BOLD](https://portal.boldsystems.org/api/) e [dataset GBIF iBOL](https://www.gbif.org/dataset/040c5662-da76-4782-a48e-cdea1892d14c) por correspondência taxonômica exata (GBIF 5213361 e 5213374). Aplicamos a mesma auditoria por mídia individual utilizada anteriormente em Acanthurus: exige ID de processo, URL, orientação/título e CC BY 4.0 GBIF coincidentes com BOLD, com atribuição não contraditória.

| Espécie global | Processos | Objetos de mídia (rótulo lateral) | Pares mídia/registro BY4 | Pares com créditos declarados não conflitantes |
|---|---:|---:|---:|---:|
| *D. holocanthus* | 125 | 50 (32) | 12 | 5 |
| *D. hystrix* | 45 | 21 (16) | 2 | 2 |

Os 125 processos holocanthus têm BIN nominal ACK7928; 42 de 45 hystrix têm AAB0446, três sem BIN. Ausência de BIN compartilhado entre estas duas consultas não verifica a espécie do peixe nem exclui conflito com outros congêneres. Não inferir que os sete pares com créditos são todos laterais; rótulo lateral não confirma conteúdo da fotografia. Ambas consultas especificamente brasileiras retornaram zero processos e zero registros GBIF desse dataset, não zero espécimes no Brasil. O conjunto de referência potencial suporta inspeção posterior de mídias de ambas as espécies, separada de campo; não é benchmark nem prova de independência dos projetos de origem. Nenhum pixel foi baixado.

Reprodução: `PYTHONPATH=src:. python -m experiments.diodon_bold_pair_preflight`. [Resultado agregado BOLD](DIODON_BOLD_PAIR_PREFLIGHT_AGGREGATE.json).

**Atualização:** o [contraste geográfico e exclusão de exposição](DIODON_ATLANTIC_EXPOSURE_20261231.pt-BR.md) preservaram 60/60 vagas globais, folga 77, mas apenas 15/60 nos lugares atlânticos selecionados. Nenhum teste ou partição liberado.

A [checagem ampliada de congêneres](DIODON_ATLANTIC_EXPOSURE_20261231.pt-BR.md#conflitos-de-bin-nos-candidatos-de-referência-bold) constatou ACK7928 também em liturosus e AAB0446 também em eydouxii: bloqueada promoção automática de rótulos pelo BIN.
