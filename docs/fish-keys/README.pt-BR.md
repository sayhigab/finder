# Finder — biblioteca de estudos individuais de chaves ictiológicas

**Última atualização:** 26/12/2026. **Progresso: 4 de 1.687 entradas estudadas integralmente (0,24%); 1.683 ainda não estudadas.** Este é o índice e resumo cumulativo de todos os relatórios individuais, não um substituto por um relatório único.

## Escopo e método de inventário

Fonte de descoberta: [FishBase, lista de chaves](https://www.fishbase.se/keys/AllKeys.php). O HTML consultado em 26/12/2026 declarou 1.687 entradas; foram contadas 1.687 linhas com código numérico e 1.687 identificadores distintos (menor 1, maior 1744; existem lacunas, portanto não percorrer simplesmente os inteiros). SHA-256 da consulta: `50f4ae1477229d72101cad49ff7fbff0e01c4ff81397d3b638c42fb15dfdda60`. A pesquisa não está restrita geograficamente. Marinhos costeiros têm prioridade inicial, não exclusividade. A lista contém também peixes continentais, larvas, adultos, níveis de espécie/família e recortes taxonômicos/regionais diferentes.

O índice é uma ferramenta bibliográfica, não uma base de conhecimento automaticamente importada para o Finder. Não redistribuímos o HTML, as tabelas completas ou as chaves originais. A contagem acompanhará as entradas do retrato consultado, com alterações de inventário separadamente documentadas; uma publicação pode conter várias chaves, cada uma terá análise própria. Um código estudado não significa uma árvore validada. Chaves não acessíveis receberão status explícito e busca por fonte original legítima, sem serem computadas como leitura concluída.

## Relatórios individuais publicados

| ID e relatório | Fonte original / escopo | Pares / posições terminais | Resultado científico e limitação |
| --- | --- | ---: | --- |
| [KEY-1016 — Opistognathidae](reports/KEY-1016.pt-BR.md) | [Smith-Vaniz, pp. 1375–1378](https://www.fao.org/4/y4162e/y4162e02.pdf), Atlântico Centro-Ocidental | 16 / 17 (2 provisórios) | Falha de conectividade confirmada na impressão; 2 pares e 2 terminais inacessíveis a partir da raiz. Revisão 2017 resolve um terminal provisório, *Lonchopisthus ancistrus*. Anatomia interna e dimorfismo limitam fotos. |
| [KEY-1027 — Carangidae em sentido histórico](reports/KEY-1027.pt-BR.md) | [Smith-Vaniz, pp. 1429–1435](https://www.fao.org/4/y4162e/y4162e06.pdf), Atlântico Centro-Ocidental | 31 / 32 | 14 pares contêm algum critério de inspeção branquial/oral/óssea. *T. marginatus* fora da chave; Trachinotidae atualmente separada de Carangidae. |
| [KEY-1056 — Chaetodontidae](reports/KEY-1056.pt-BR.md) | [Burgess, p. 1664](https://www.fao.org/4/y4162e/y4162e33.pdf), Atlântico Centro-Ocidental | 6 / 7 | Marcações e morfometria visual promissoras; três contagens de espinhos contradizem as fichas, confirmado na imagem original. *Prognathodes brasiliensis* na lista, sem terminal. |
| [KEY-1109 — Tetraodontidae](reports/KEY-1109.pt-BR.md) | [Shipp, pp. 1989–1991](https://www.fao.org/4/y4162e/y4162e70.pdf), Atlântico Centro-Ocidental | 15 / 16 (15 espécies) | *S. greeleyi* tem duas terminações; revisão 2023 reatribuiu espécime brasileiro antes rotulado *S. spengleri* a *S. camila*. Revisão de Colomesus/Sphoeroides e conflitos merísticos. |

**Totais de leitura:** 68 pares, 136 alternativas e 72 posições terminais impressas, incluindo terminais repetidos/provisórios. Não são 72 espécies válidas nem identificações verificadas. 4/4 chaves lidas na íntegra; 0/4 autorizadas para execução automática. Taxonomia contemporânea e observabilidade ainda não foram validadas integralmente. Nenhuma imagem, treinamento ou acurácia produzida neste levantamento.

## Síntese integrada e implicações para o projeto

1. **Integridade da chave não deve ser presumida.** KEY-1016 tem um salto editorial que deixa uma subárvore inalcançável; KEY-1056 apresenta contagens incompatíveis dentro da mesma publicação. Validador futuro precisa reconhecer nós inacessíveis, ciclos, referências inválidas, inconsistências entre chave e diagnóstico, e cobertura lista-terminal. Uma divergência não pode ser resolvida silenciosamente pelo código.
2. **Cobertura é um conjunto aberto, não um filtro rígido de região.** KEY-1027 omite *T. marginatus*; KEY-1056 menciona espécie que não entra nos terminais; KEY-1109 antecede descrição de *S. camila*. Preservar candidatos externos e possibilidade de abstenção. Incluir negativos próximos, não somente outras famílias fáceis.
3. **Múltiplos percursos podem ser biologicamente corretos.** KEY-1109 apresenta a mesma espécie em duas terminações. A representação precisa preservar variação intraespecífica, estágio/sexo, intervalos, sinônimos e diferentes combinações diagnósticas, sem impor árvore idealizada que associa uma espécie a um único percurso.
4. **A observabilidade é local à estrutura.** As chaves exigem desde padrão de faixas e contorno de nadadeiras até dentes, poros, contagens branquiais e vértebras. Uma foto lateral ou subaquática não mostra todos. Estados de valor observado, ausência confirmada, não observável e indeterminado são distintos. Não imputar atributo a partir da classificação.
5. **Versão taxonômica acompanha a evidência.** Mudança de família (KEY-1027), terminal provisório descrito (KEY-1016), espécie equivocadamente rotulada (KEY-1109) e anos de autoria inconsistentes (KEY-1056) exigem fonte por caráter, identificação por exemplar e mapa de sinônimos versionados. Não substituir rótulo histórico sem trilha de evidência.
6. **Hipótese de motor:** visão para localizar/estimar caracteres, seguida de interpretação explicável que conserva candidatos compatíveis e solicita nova observação quando necessária. Comparar com classificador visual no mesmo teste independente. Nenhuma arquitetura ou grupo definido antes de revisão biológica; meta top-1 ≥80% independente permanece requisito, não promessa.

## Como interpretar e ampliar a biblioteca

Cada relatório terá: identificação bibliográfica, edição/páginas, estado de leitura (integral, parcial, inacessível), estrutura e terminais verificados quando possível, crítica de caracteres e modalidade de observação, fontes modernas e status nomenclatural, limitações, riscos de confusão, proposta de teste, direitos e conclusão. Quando a fonte não cobre o grupo inteiro, explicitar essa lacuna. Distinção entre: (a) leitura completa da chave; (b) revisão completa de cada espécie; (c) validação experimental. A primeira não garante as demais.

Próximas chaves candidatas: [KEY-265 (Trachinotus do Pacífico)](https://www.fishbase.se/keys/description.php?keycode=265), [KEY-1480 (Trachinotus do oeste africano)](https://www.fishbase.se/keys/description.php?keycode=1480), [KEY-771 (Chaetodon do Pacífico)](https://www.fishbase.se/keys/description.php?keycode=771), [KEY-1734 (Roa, revisão 2022)](https://www.fishbase.se/keys/description.php?keycode=1734). Não marcar como completas até ler a fonte original. Considerar revisões de 2017/2018/2023 localizadas pelos relatórios para ampliar a biblioteca, mesmo quando não constarem do índice. O total de entradas FishBase e estudos suplementares deve ser contado separadamente.

Relatórios e síntese mantidos somente nesta branch científica. [Estratégia geral](../FISH_DICHOTOMOUS_KEYS.pt-BR.md) e [fundamentação do projeto](../FISH_RESEARCH_SCOPE.pt-BR.md). A licença do Finder não se estende automaticamente às fontes, bases e ilustrações de terceiros.
